#!/usr/bin/env python3
"""
XMPT Agent - An intelligent agent for interacting with the XMPT API
via the Model Context Protocol
"""

import os
import json
import logging
import argparse
from typing import Dict, List, Any, Optional, Union, Tuple
from datetime import date, datetime, timedelta
from uuid import UUID
from dataclasses import asdict
import time

# Import the MCP library
from xmpt_mcp import (
    XMPTModelContextProtocol,
    Entity, 
    Person, 
    Address, 
    Document, 
    Certificate,
    AcceptStatus,
    PersonType,
    PermissionLevel,
    MemberRole
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("xmpt_agent.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("XMPT-Agent")


class XMPTAgent:
    """
    Intelligent agent for automating tasks with the XMPT API using the MCP client
    """
    
    def __init__(self, config_path: str = "config.json"):
        """
        Initialize the XMPT Agent
        
        Args:
            config_path: Path to the configuration file
        """
        self.config_path = config_path
        self.config = self._load_config()
        self.mcp = XMPTModelContextProtocol(base_url=self.config.get("base_url", "https://service.xmpt.us"))
        self.authenticated = False
        # Cache for reference data
        self.cache = {
            "countries": [],
            "states": {},  # Keyed by country_id
            "cities": {},  # Keyed by state_id
            "document_types": {},  # Keyed by person_type
            "forms": [],
            "reasons": [],
            "qualifiers": {}  # Keyed by reason_id
        }
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Load the configuration from a JSON file
        
        Returns:
            Dictionary containing configuration values
        """
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            else:
                logger.warning(f"Config file {self.config_path} not found. Using defaults.")
                return {}
        except Exception as e:
            logger.error(f"Error loading config: {str(e)}")
            return {}
    
    def _save_config(self) -> bool:
        """
        Save the configuration to a JSON file
        
        Returns:
            True if successful, False otherwise
        """
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
            return True
        except Exception as e:
            logger.error(f"Error saving config: {str(e)}")
            return False
    
    def authenticate(self) -> bool:
        """
        Authenticate with the XMPT API
        
        Returns:
            True if authentication was successful, False otherwise
        """
        # Check if we have a session_id in the config
        if "session_id" in self.config and "csrf_token" in self.config:
            # Try to use the stored session
            self.mcp.session_id = self.config["session_id"]
            self.mcp.csrf_token = self.config["csrf_token"]
            self.mcp.session.cookies.update({"sessionid": self.mcp.session_id})
            
            # Verify the session is still valid by making a simple API call
            try:
                response = self.mcp.session.get(
                    f"{self.mcp.base_url}/api/users/profile-valid/",
                    headers=self.mcp._get_headers()
                )
                if response.status_code == 200:
                    logger.info("Reused existing session.")
                    self.authenticated = True
                    return True
                else:
                    logger.info("Stored session expired. Logging in again.")
            except Exception:
                logger.info("Stored session verification failed. Logging in again.")
        
        # If no valid session, login with username and password
        if "username" in self.config and "password" in self.config:
            result = self.mcp.login(
                username=self.config["username"],
                password=self.config["password"]
            )
            
            if result:
                # Store the session info
                self.config["session_id"] = self.mcp.session_id
                self.config["csrf_token"] = self.mcp.csrf_token
                self._save_config()
                self.authenticated = True
                return True
        
        logger.error("Authentication failed. Please check your credentials.")
        self.authenticated = False
        return False
    
    def ensure_authenticated(self) -> bool:
        """
        Ensure the agent is authenticated before making API calls
        
        Returns:
            True if authenticated, False otherwise
        """
        if not self.authenticated:
            return self.authenticate()
        return True
    
    def load_reference_data(self) -> bool:
        """
        Load and cache reference data from the API
        
        Returns:
            True if successful, False otherwise
        """
        if not self.ensure_authenticated():
            return False
        
        try:
            # Load countries
            logger.info("Loading countries...")
            self.cache["countries"] = self.mcp.get_countries()
            
            # Load document types for both person types
            logger.info("Loading document types...")
            self.cache["document_types"][PersonType.PHYSICAL_PERSON.value] = self.mcp.get_document_types(PersonType.PHYSICAL_PERSON)
            self.cache["document_types"][PersonType.LEGAL_ENTITY.value] = self.mcp.get_document_types(PersonType.LEGAL_ENTITY)
            
            # Load forms
            logger.info("Loading forms...")
            self.cache["forms"] = self.mcp.get_forms()
            
            # Load reasons
            logger.info("Loading reasons...")
            self.cache["reasons"] = self.mcp.get_reasons()
            
            # Load qualifiers for each reason
            logger.info("Loading qualifiers...")
            for reason in self.cache["reasons"]:
                reason_id = UUID(reason["id"])
                self.cache["qualifiers"][str(reason_id)] = self.mcp.get_qualifiers(reason_id=reason_id)
            
            logger.info("Reference data loaded successfully.")
            return True
        
        except Exception as e:
            logger.error(f"Error loading reference data: {str(e)}")
            return False
    
    def find_entity_by_name(self, name_query: str) -> List[Entity]:
        """
        Find entities by name
        
        Args:
            name_query: The name to search for
            
        Returns:
            List of matching Entity objects
        """
        if not self.ensure_authenticated():
            return []
        
        try:
            return self.mcp.list_entities(params={"search": name_query})
        except Exception as e:
            logger.error(f"Error finding entity: {str(e)}")
            return []
    
    def get_entity_details(self, entity_id: int) -> Dict[str, Any]:
        """
        Get comprehensive details for an entity
        
        Args:
            entity_id: The ID of the entity
            
        Returns:
            Dictionary with entity details and related objects
        """
        if not self.ensure_authenticated():
            return {}
        
        try:
            # Get the entity
            entity = self.mcp.get_entity(entity_id)
            if not entity:
                logger.error(f"Entity {entity_id} not found.")
                return {}
            
            # Get entity details
            result = {
                "entity": asdict(entity),
                "addresses": [],
                "documents": [],
                "certificates": {
                    "presented": [],
                    "received": []
                }
            }
            
            # Get addresses
            addresses_response = self.mcp.session.get(
                f"{self.mcp.base_url}/api/entity-addresses/",
                params={"entity": entity_id},
                headers=self.mcp._get_headers()
            )
            
            if addresses_response.status_code == 200:
                addresses_data = addresses_response.json()
                for address_data in addresses_data.get("results", []):
                    address_id = address_data.get("id")
                    address = self.mcp.get_address(address_id)
                    if address:
                        result["addresses"].append(asdict(address))
            
            # Get documents
            documents_response = self.mcp.session.get(
                f"{self.mcp.base_url}/api/entity-documents/",
                params={"entity": entity_id},
                headers=self.mcp._get_headers()
            )
            
            if documents_response.status_code == 200:
                documents_data = documents_response.json()
                for document_data in documents_data.get("results", []):
                    document_id = document_data.get("id")
                    document = self.mcp.get_document(document_id)
                    if document:
                        result["documents"].append(asdict(document))
            
            # Get certificates presented (where entity is seller)
            presented_response = self.mcp.session.get(
                f"{self.mcp.base_url}/api/certificates-presented/",
                params={"seller": entity_id},
                headers=self.mcp._get_headers()
            )
            
            if presented_response.status_code == 200:
                presented_data = presented_response.json()
                for cert_data in presented_data.get("results", []):
                    cert_id = cert_data.get("id")
                    certificate = self.mcp.get_certificate(cert_id)
                    if certificate:
                        result["certificates"]["presented"].append(asdict(certificate))
            
            # Get certificates received (where entity is buyer)
            received_response = self.mcp.session.get(
                f"{self.mcp.base_url}/api/certificates-received/",
                params={"buyer": entity_id},
                headers=self.mcp._get_headers()
            )
            
            if received_response.status_code == 200:
                received_data = received_response.json()
                for cert_data in received_data.get("results", []):
                    cert_id = cert_data.get("id")
                    certificate = self.mcp.get_certificate(cert_id)
                    if certificate:
                        result["certificates"]["received"].append(asdict(certificate))
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting entity details: {str(e)}")
            return {}
    
    def find_document_type(self, person_type: PersonType, search_term: str) -> Optional[Dict[str, Any]]:
        """
        Find a document type by name or code
        
        Args:
            person_type: The type of person (PHYSICAL_PERSON or LEGAL_ENTITY)
            search_term: The name or code to search for
            
        Returns:
            Document type dictionary if found, None otherwise
        """
        if not self.cache["document_types"]:
            self.load_reference_data()
        
        doc_types = self.cache["document_types"].get(person_type.value, [])
        
        for doc_type in doc_types:
            if (search_term.lower() in doc_type.get("name", "").lower() or 
                search_term.lower() in doc_type.get("code", "").lower()):
                return doc_type
        
        return None
    
    def find_reason(self, search_term: str) -> Optional[Dict[str, Any]]:
        """
        Find a reason by name
        
        Args:
            search_term: The name to search for
            
        Returns:
            Reason dictionary if found, None otherwise
        """
        if not self.cache["reasons"]:
            self.load_reference_data()
        
        for reason in self.cache["reasons"]:
            if search_term.lower() in reason.get("name", "").lower():
                return reason
        
        return None
    
    def create_entity_document(self, entity_id: int, document_data: Dict[str, Any]) -> Optional[Document]:
        """
        Create a document for an entity
        
        Args:
            entity_id: The ID of the entity
            document_data: Dictionary with document data
            
        Returns:
            Created Document object if successful, None otherwise
        """
        if not self.ensure_authenticated():
            return None
        
        try:
            # Prepare document
            document = Document(
                entity=entity_id,
                number=document_data.get("number"),
                date=document_data.get("date") or date.today(),
                type=document_data.get("type"),
                country=document_data.get("country"),
                state=document_data.get("state"),
                files=document_data.get("files", [])
            )
            
            # Add optional fields
            if "valid_to" in document_data:
                document.valid_to = document_data["valid_to"]
            if "county" in document_data:
                document.county = document_data["county"]
            if "city" in document_data:
                document.city = document_data["city"]
            
            # Create document
            return self.mcp.create_document(document)
            
        except Exception as e:
            logger.error(f"Error creating document: {str(e)}")
            return None
    
    def create_entity_address(self, entity_id: int, address_data: Dict[str, Any]) -> Optional[Address]:
        """
        Create an address for an entity
        
        Args:
            entity_id: The ID of the entity
            address_data: Dictionary with address data
            
        Returns:
            Created Address object if successful, None otherwise
        """
        if not self.ensure_authenticated():
            return None
        
        try:
            # Prepare address
            address = Address(
                entity=entity_id,
                type=address_data.get("type", "office"),
                country=address_data.get("country"),
                state=address_data.get("state"),
                city=address_data.get("city"),
                street=address_data.get("street"),
                building_number=address_data.get("building_number"),
                postal_code=address_data.get("postal_code"),
                is_default=address_data.get("is_default", False)
            )
            
            # Add optional fields
            if "apt_suit" in address_data:
                address.apt_suit = address_data["apt_suit"]
            if "county" in address_data:
                address.county = address_data["county"]
            if "date" in address_data:
                address.date = address_data["date"]
            if "valid_to" in address_data:
                address.valid_to = address_data["valid_to"]
            if "name" in address_data:
                address.name = address_data["name"]
            
            # Create address
            return self.mcp.create_address(address)
            
        except Exception as e:
            logger.error(f"Error creating address: {str(e)}")
            return None
    
    def create_certificate(self, certificate_data: Dict[str, Any]) -> Optional[Certificate]:
        """
        Create a certificate
        
        Args:
            certificate_data: Dictionary with certificate data
            
        Returns:
            Created Certificate object if successful, None otherwise
        """
        if not self.ensure_authenticated():
            return None
        
        try:
            # Prepare certificate
            certificate = Certificate(
                buyer=certificate_data.get("buyer"),
                date=certificate_data.get("date") or date.today(),
                data=certificate_data.get("data", {}),
                seller=certificate_data.get("seller"),
                buyer_address=certificate_data.get("buyer_address"),
                seller_address=certificate_data.get("seller_address"),
                seller_data=certificate_data.get("seller_data"),
                reason=certificate_data.get("reason"),
                qualifier=certificate_data.get("qualifier"),
                xmpt_form=certificate_data.get("xmpt_form")
            )
            
            # Create certificate
            return self.mcp.create_certificate(certificate)
            
        except Exception as e:
            logger.error(f"Error creating certificate: {str(e)}")
            return None
    
    def process_certificates_batch(self, comment: str) -> bool:
        """
        Process a batch of certificates using the CereTax transfer system
        
        Args:
            comment: Comment to filter certificates
            
        Returns:
            True if processing was successful, False otherwise
        """
        if not self.ensure_authenticated():
            return False
        
        try:
            return self.mcp.process_certificates(comment)
        except Exception as e:
            logger.error(f"Error processing certificates: {str(e)}")
            return False
    
    def update_entity_profile(self, entity_id: int, profile_data: Dict[str, Any]) -> bool:
        """
        Update an entity's profile
        
        Args:
            entity_id: The ID of the entity
            profile_data: Dictionary with profile data
            
        Returns:
            True if update was successful, False otherwise
        """
        if not self.ensure_authenticated():
            return False
        
        try:
            # Get the current entity
            entity = self.mcp.get_entity(entity_id)
            if not entity:
                logger.error(f"Entity {entity_id} not found.")
                return False
            
            # Prepare update data
            update_data = {}
            if "name" in profile_data:
                update_data["name"] = profile_data["name"]
            if "email" in profile_data:
                update_data["email"] = profile_data["email"]
            if "profile" in profile_data:
                update_data["profile"] = profile_data["profile"]
            if "is_draft" in profile_data:
                update_data["is_draft"] = profile_data["is_draft"]
            
            # Update entity
            response = self.mcp.session.patch(
                f"{self.mcp.base_url}/api/entities/{entity_id}/",
                headers=self.mcp._get_headers(),
                json=update_data
            )
            
            if response.status_code == 200:
                logger.info(f"Entity {entity_id} updated successfully.")
                return True
            else:
                logger.error(f"Entity update failed with status {response.status_code}.")
                return False
            
        except Exception as e:
            logger.error(f"Error updating entity profile: {str(e)}")
            return False
    
    def monitor_expiring_certificates(self, days_before: int = 30) -> List[Dict[str, Any]]:
        """
        Monitor certificates that are about to expire
        
        Args:
            days_before: Number of days before expiration to check
            
        Returns:
            List of certificates about to expire
        """
        if not self.ensure_authenticated():
            return []
        
        try:
            # Get the current date
            today = date.today()
            expiration_threshold = today + timedelta(days=days_before)
            
            # Get all certificates
            certificates = self.mcp.list_certificates()
            
            # Filter certificates about to expire
            expiring_certificates = []
            for cert in certificates:
                if cert.expire and cert.expire <= expiration_threshold and cert.is_valid:
                    # Get additional certificate details
                    expiring_certificates.append({
                        "id": cert.id,
                        "buyer": self.mcp.get_entity(cert.buyer).name if cert.buyer else None,
                        "seller": self.mcp.get_entity(cert.seller).name if cert.seller else None,
                        "expire": cert.expire,
                        "days_remaining": (cert.expire - today).days,
                        "status": cert.accept_status
                    })
            
            return expiring_certificates
            
        except Exception as e:
            logger.error(f"Error monitoring expiring certificates: {str(e)}")
            return []
    
    def get_certificate_activity(self, days_back: int = 30) -> Dict[str, Any]:
        """
        Get certificate activity statistics
        
        Args:
            days_back: Number of days to look back
            
        Returns:
            Dictionary with certificate activity statistics
        """
        if not self.ensure_authenticated():
            return {}
        
        try:
            # Get the date range
            today = date.today()
            start_date = today - timedelta(days=days_back)
            
            # Get all certificates
            certificates = self.mcp.list_certificates()
            
            # Analyze certificate activity
            stats = {
                "total": len(certificates),
                "by_status": {
                    "pending": 0,
                    "approved": 0,
                    "rejected": 0,
                    "no_status": 0
                },
                "created_in_period": 0,
                "expiring_in_next_30_days": 0,
                "expired": 0
            }
            
            for cert in certificates:
                # Status counts
                if cert.accept_status == AcceptStatus.PENDING:
                    stats["by_status"]["pending"] += 1
                elif cert.accept_status == AcceptStatus.APPROVED:
                    stats["by_status"]["approved"] += 1
                elif cert.accept_status == AcceptStatus.REJECTED:
                    stats["by_status"]["rejected"] += 1
                else:
                    stats["by_status"]["no_status"] += 1
                
                # Creation date analysis
                if cert.created and cert.created.date() >= start_date:
                    stats["created_in_period"] += 1
                
                # Expiration analysis
                if cert.expire:
                    if cert.expire < today:
                        stats["expired"] += 1
                    elif cert.expire <= today + timedelta(days=30):
                        stats["expiring_in_next_30_days"] += 1
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting certificate activity: {str(e)}")
            return {}
    
    def search_certificates(self, search_params: Dict[str, Any]) -> List[Certificate]:
        """
        Search for certificates with flexible parameters
        
        Args:
            search_params: Dictionary with search parameters
            
        Returns:
            List of matching certificates
        """
        if not self.ensure_authenticated():
            return []
        
        try:
            # Prepare query parameters
            params = {}
            
            # Add search parameters
            if "buyer" in search_params:
                params["buyer"] = search_params["buyer"]
            if "seller" in search_params:
                params["seller"] = search_params["seller"]
            if "search" in search_params:
                params["search"] = search_params["search"]
            
            # Add pagination parameters
            if "start" in search_params:
                params["start"] = search_params["start"]
            if "length" in search_params:
                params["length"] = search_params["length"]
            
            # Search certificates
            return self.mcp.list_certificates(params=params)
            
        except Exception as e:
            logger.error(f"Error searching certificates: {str(e)}")
            return []
    
    def bulk_approve_certificates(self, certificate_ids: List[int], 
                                valid_from: Optional[date] = None,
                                valid_to: Optional[date] = None) -> Tuple[int, int]:
        """
        Approve multiple certificates in bulk
        
        Args:
            certificate_ids: List of certificate IDs to approve
            valid_from: Optional valid from date for all certificates
            valid_to: Optional valid to date for all certificates
            
        Returns:
            Tuple of (number of successes, number of failures)
        """
        if not self.ensure_authenticated():
            return (0, len(certificate_ids))
        
        # Set default dates if not provided
        if not valid_from:
            valid_from = date.today()
        if not valid_to:
            valid_to = valid_from + timedelta(days=365)  # Default to one year
        
        successes = 0
        failures = 0
        
        for cert_id in certificate_ids:
            try:
                result = self.mcp.update_certificate_status(
                    certificate_id=cert_id,
                    accept_status=AcceptStatus.APPROVED,
                    comments="Bulk approval via XMPT Agent",
                    valid_from=valid_from,
                    valid_to=valid_to
                )
                
                if result:
                    successes += 1
                    logger.info(f"Certificate {cert_id} approved successfully.")
                else:
                    failures += 1
                    logger.error(f"Failed to approve certificate {cert_id}.")
                
                # Add a small delay to avoid overwhelming the API
                time.sleep(0.2)
                
            except Exception as e:
                failures += 1
                logger.error(f"Error approving certificate {cert_id}: {str(e)}")
        
        return (successes, failures)
    
    def create_entity_with_details(self, entity_data: Dict[str, Any]) -> Optional[int]:
        """
        Create a new entity with associated details (address, documents)
        
        Args:
            entity_data: Dictionary with entity and associated data
            
        Returns:
            ID of the created entity if successful, None otherwise
        """
        if not self.ensure_authenticated():
            return None
        
        try:
            # Create entity
            entity_response = self.mcp.session.post(
                f"{self.mcp.base_url}/api/entities/create-community/",
                headers=self.mcp._get_headers(),
                json={
                    "name": entity_data.get("name"),
                    "email": entity_data.get("email"),
                    "business_name": entity_data.get("business_name"),
                    "brand_name": entity_data.get("brand_name", entity_data.get("name")),
                }
            )
            
            if entity_response.status_code not in [200, 201]:
                logger.error(f"Entity creation failed with status {entity_response.status_code}.")
                return None
            
            entity_result = entity_response.json()
            entity_id = entity_result.get("id")
            
            if not entity_id:
                logger.error("Entity created but ID not returned.")
                return None
            
            logger.info(f"Entity created with ID: {entity_id}")
            
            # Create address if provided
            if "address" in entity_data:
                address_data = entity_data["address"]
                address_data["entity"] = entity_id
                address_data["is_default"] = True
                
                address = self.create_entity_address(entity_id, address_data)
                if not address:
                    logger.warning(f"Failed to create address for entity {entity_id}.")
            
            # Create documents if provided
            if "documents" in entity_data and isinstance(entity_data["documents"], list):
                for doc_data in entity_data["documents"]:
                    doc_data["entity"] = entity_id
                    document = self.create_entity_document(entity_id, doc_data)
                    if not document:
                        logger.warning(f"Failed to create document for entity {entity_id}.")
            
            return entity_id
            
        except Exception as e:
            logger.error(f"Error creating entity with details: {str(e)}")
            return None
    
    def close(self) -> None:
        """
        Close the agent and clean up resources
        """
        if self.authenticated:
            self.mcp.logout()
            self.authenticated = False
        logger.info("XMPT Agent closed.")


# Command-line interface
def main():
    parser = argparse.ArgumentParser(description="XMPT Agent - Automate interactions with the XMPT API")
    parser.add_argument("--config", default="config.json", help="Path to configuration file")
    parser.add_argument("--action", required=True, choices=[
        "authenticate", "entity-search", "certificate-search", "expiring-certificates",
        "certificate-activity", "load-reference-data"
    ], help="Action to perform")
    parser.add_argument("--params", help="JSON string with action parameters")
    
    args = parser.parse_args()
    
    # Initialize agent
    agent = XMPTAgent(config_path=args.config)
    
    # Parse parameters
    params = {}
    if args.params:
        try:
            params = json.loads(args.params)
        except json.JSONDecodeError:
            print("Error: Invalid JSON parameters")
            return
    
    # Perform action
    if args.action == "authenticate":
        success = agent.authenticate()
        print(f"Authentication {'successful' if success else 'failed'}.")
    
    elif args.action == "entity-search":
        if "query" not in params:
            print("Error: Missing 'query' parameter")
            return
        
        agent.authenticate()
        success = agent.load_reference_data()
        if success:
            print("Reference data loaded successfully.")
            
            # Print some stats about the loaded data
            print(f"  Countries: {len(agent.cache['countries'])}")
            print(f"  Document types (physical person): {len(agent.cache['document_types'].get(PersonType.PHYSICAL_PERSON.value, []))}")
            print(f"  Document types (legal entity): {len(agent.cache['document_types'].get(PersonType.LEGAL_ENTITY.value, []))}")
            print(f"  Forms: {len(agent.cache['forms'])}")
            print(f"  Reasons: {len(agent.cache['reasons'])}")
            print(f"  Qualifiers: {sum(len(quals) for quals in agent.cache['qualifiers'].values())}")
        else:
            print("Failed to load reference data.")
    
    # Clean up
    agent.close()


if __name__ == "__main__":
    main()

        entities = agent.find_entity_by_name(params["query"])
        print(f"Found {len(entities)} entities:")
        for entity in entities:
            print(f"  ID: {entity.id}, Name: {entity.name}, Type: {entity.type}")
    
    elif args.action == "certificate-search":
        agent.authenticate()
        certificates = agent.search_certificates(params)
        print(f"Found {len(certificates)} certificates:")
        for cert in certificates:
            print(f"  ID: {cert.id}, Date: {cert.date}, Status: {cert.accept_status}")
    
    elif args.action == "expiring-certificates":
        days = params.get("days", 30)
        agent.authenticate()
        expiring = agent.monitor_expiring_certificates(days_before=days)
        print(f"Found {len(expiring)} certificates expiring in the next {days} days:")
        for cert in expiring:
            print(f"  ID: {cert['id']}, Expires: {cert['expire']}, Days left: {cert['days_remaining']}")
            print(f"  Buyer: {cert['buyer']}, Seller: {cert['seller']}")
            print()
    
    elif args.action == "certificate-activity":
        days = params.get("days", 30)
        agent.authenticate()
        activity = agent.get_certificate_activity(days_back=days)
        print(f"Certificate activity for the past {days} days:")
        print(f"  Total certificates: {activity.get('total', 0)}")
        print(f"  Created in period: {activity.get('created_in_period', 0)}")
        print(f"  Status breakdown:")
        for status, count in activity.get('by_status', {}).items():
            print(f"    {status}: {count}")
        print(f"  Expiring in next 30 days: {activity.get('expiring_in_next_30_days', 0)}")
        print(f"  Expired: {activity.get('expired', 0)}")
    
    elif args.action == "load-reference-data":
        agent.authenticate()