import requests
import json
import logging
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from uuid import UUID


# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("XMPT-MCP")


class AcceptStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class PersonType(str, Enum):
    PHYSICAL_PERSON = "physical_person"
    LEGAL_ENTITY = "legal_entity"


class PermissionLevel(str, Enum):
    PUBLIC = "public"
    PROTECTED = "protected"
    PRIVATE = "private"


class MemberRole(str, Enum):
    OWNER = "owner"
    MEMBER = "member"
    APPROVER = "approver"


@dataclass
class ModelContext:
    """Base class for context objects in the MCP"""
    id: Optional[int] = None
    created: Optional[datetime] = None
    modified: Optional[datetime] = None
    author: Optional[int] = None
    modifier: Optional[int] = None
    permission: Optional[PermissionLevel] = None
    

@dataclass
class Entity(ModelContext):
    """Entity context model"""
    name: str
    type: PersonType
    email: Optional[str] = None
    profile: Optional[str] = None
    is_draft: bool = False
    guid: Optional[UUID] = None
    qrcode: Optional[str] = None
    subscription_tier: str = "free"
    expired: Optional[date] = None
    status: Optional[str] = None
    parent: Optional[int] = None
    

@dataclass
class Person(ModelContext):
    """Person context model"""
    first_name: str
    last_name: str
    middle_name: Optional[str] = None
    birth_date: Optional[date] = None
    signature_name: Optional[str] = None
    signature_date: Optional[datetime] = None
    user: Optional[int] = None
    entity: Optional[int] = None


@dataclass
class Address(ModelContext):
    """Address context model"""
    entity: int
    type: str
    country: Optional[UUID] = None
    state: Optional[UUID] = None
    city: Optional[UUID] = None
    county: Optional[str] = None
    street: Optional[str] = None
    building_number: Optional[str] = None
    apt_suit: Optional[str] = None
    postal_code: Optional[str] = None
    is_default: bool = False
    date: Optional[date] = None
    valid_to: Optional[date] = None
    is_valid: bool = True
    map_id: Optional[str] = None
    name: Optional[str] = None


@dataclass
class Document(ModelContext):
    """Document context model"""
    entity: int
    number: str
    date: date
    type: Optional[UUID] = None
    country: Optional[UUID] = None
    state: Optional[UUID] = None
    county: Optional[UUID] = None
    city: Optional[UUID] = None
    valid_to: Optional[date] = None
    is_valid: bool = True
    qrcode: Optional[str] = None
    guid: Optional[UUID] = None
    files: List[int] = field(default_factory=list)


@dataclass
class Certificate(ModelContext):
    """Certificate context model"""
    buyer: int
    date: date
    data: Dict[str, Any] = field(default_factory=dict)
    seller: Optional[int] = None
    buyer_address: Optional[int] = None
    seller_address: Optional[int] = None
    seller_data: Optional[Dict[str, Any]] = None
    reason: Optional[UUID] = None
    qualifier: Optional[UUID] = None
    xmpt_form: Optional[UUID] = None
    accept_status: Optional[AcceptStatus] = None
    is_valid: bool = True
    expire: Optional[date] = None
    person: Optional[int] = None
    certificate_approver: Optional[int] = None
    pdf: Optional[str] = None
    qrcode: Optional[str] = None


class XMPTModelContextProtocol:
    """
    Model Context Protocol client for the XMPT API
    
    This client maintains context across API operations and provides
    a standardized interface for interacting with the XMPT API.
    """
    
    def __init__(self, base_url: str, auth_token: Optional[str] = None, session_id: Optional[str] = None):
        """
        Initialize the MCP client
        
        Args:
            base_url: The base URL for the XMPT API
            auth_token: Optional auth token for API authorization
            session_id: Optional session ID for cookie authentication
        """
        self.base_url = base_url.rstrip('/')
        self.auth_token = auth_token
        self.session_id = session_id
        self.context = {}  # Store contexts by type and ID
        
        # Initialize session
        self.session = requests.Session()
        
        # Set up authentication
        if auth_token:
            self.session.headers.update({"Authorization": f"Token {auth_token}"})
        if session_id:
            self.session.cookies.update({"sessionid": session_id})
    
    def _get_headers(self) -> Dict[str, str]:
        """Get headers for API requests"""
        headers = {"Content-Type": "application/json"}
        if hasattr(self, 'csrf_token') and self.csrf_token:
            headers["X-CSRFToken"] = self.csrf_token
        return headers
    
    def login(self, username: str, password: str) -> bool:
        """
        Log in to the XMPT API
        
        Args:
            username: The username for authentication
            password: The password for authentication
            
        Returns:
            bool: True if login was successful, False otherwise
        """
        url = f"{self.base_url}/api/users/login/"
        data = {"username": username, "password": password}
        
        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()
            
            result = response.json()
            self.session_id = result.get("sessionid")
            self.csrf_token = result.get("csrftoken")
            
            if self.session_id:
                self.session.cookies.update({"sessionid": self.session_id})
                logger.info("Login successful")
                return True
            
            logger.error("Login failed: Session ID not received")
            return False
            
        except requests.RequestException as e:
            logger.error(f"Login failed: {str(e)}")
            return False
    
    def logout(self) -> bool:
        """
        Log out from the XMPT API
        
        Returns:
            bool: True if logout was successful, False otherwise
        """
        url = f"{self.base_url}/api/users/logout/"
        
        try:
            response = self.session.post(url, headers=self._get_headers())
            response.raise_for_status()
            
            # Clear session data
            self.session_id = None
            self.csrf_token = None
            self.session.cookies.clear()
            
            logger.info("Logout successful")
            return True
            
        except requests.RequestException as e:
            logger.error(f"Logout failed: {str(e)}")
            return False
    
    def _store_context(self, context_type: str, context_obj: Any) -> None:
        """
        Store a context object
        
        Args:
            context_type: The type of context object
            context_obj: The context object to store
        """
        if not hasattr(self.context, context_type):
            self.context[context_type] = {}
        
        if hasattr(context_obj, 'id') and context_obj.id:
            self.context[context_type][context_obj.id] = context_obj
    
    def _get_context(self, context_type: str, context_id: int) -> Optional[Any]:
        """
        Get a context object
        
        Args:
            context_type: The type of context object
            context_id: The ID of the context object
            
        Returns:
            The context object if found, None otherwise
        """
        if context_type not in self.context:
            return None
        
        return self.context[context_type].get(context_id)
    
    # Entity operations
    
    def get_entity(self, entity_id: int) -> Optional[Entity]:
        """
        Get an entity by ID
        
        Args:
            entity_id: The ID of the entity
            
        Returns:
            An Entity object if found, None otherwise
        """
        # Check context first
        entity = self._get_context("entities", entity_id)
        if entity:
            return entity
        
        url = f"{self.base_url}/api/entities/{entity_id}/"
        
        try:
            response = self.session.get(url, headers=self._get_headers())
            response.raise_for_status()
            
            data = response.json()
            entity = Entity(
                id=data.get("id"),
                name=data.get("name"),
                type=data.get("type"),
                email=data.get("email"),
                profile=data.get("profile"),
                is_draft=data.get("is_draft", False),
                guid=data.get("guid"),
                qrcode=data.get("qrcode"),
                subscription_tier=data.get("subscription_tier", "free"),
                expired=data.get("expired"),
                status=data.get("status"),
                created=data.get("created"),
                modified=data.get("modified"),
                author=data.get("author"),
                modifier=data.get("modifier"),
                parent=data.get("parent"),
            )
            
            # Store in context
            self._store_context("entities", entity)
            return entity
            
        except requests.RequestException as e:
            logger.error(f"Failed to get entity {entity_id}: {str(e)}")
            return None
    
    def list_entities(self, params: Optional[Dict[str, Any]] = None) -> List[Entity]:
        """
        List entities with optional filtering
        
        Args:
            params: Optional query parameters for filtering
            
        Returns:
            A list of Entity objects
        """
        url = f"{self.base_url}/api/entities/"
        
        try:
            response = self.session.get(url, headers=self._get_headers(), params=params)
            response.raise_for_status()
            
            data = response.json()
            entities = []
            
            for item in data.get("results", []):
                entity = Entity(
                    id=item.get("id"),
                    name=item.get("name"),
                    type=item.get("type"),
                    email=item.get("email"),
                    profile=item.get("profile"),
                    is_draft=item.get("is_draft", False),
                    guid=item.get("guid"),
                    qrcode=item.get("qrcode"),
                    subscription_tier=item.get("subscription_tier", "free"),
                    expired=item.get("expired"),
                    status=item.get("status"),
                    created=item.get("created"),
                    modified=item.get("modified"),
                    author=item.get("author"),
                    modifier=item.get("modifier"),
                    parent=item.get("parent"),
                )
                
                # Store in context
                self._store_context("entities", entity)
                entities.append(entity)
            
            return entities
            
        except requests.RequestException as e:
            logger.error(f"Failed to list entities: {str(e)}")
            return []
    
    # Certificate operations
    
    def get_certificate(self, certificate_id: int) -> Optional[Certificate]:
        """
        Get a certificate by ID
        
        Args:
            certificate_id: The ID of the certificate
            
        Returns:
            A Certificate object if found, None otherwise
        """
        # Check context first
        certificate = self._get_context("certificates", certificate_id)
        if certificate:
            return certificate
        
        url = f"{self.base_url}/api/certificates/{certificate_id}/"
        
        try:
            response = self.session.get(url, headers=self._get_headers())
            response.raise_for_status()
            
            data = response.json()
            certificate = Certificate(
                id=data.get("id"),
                buyer=data.get("buyer"),
                seller=data.get("seller"),
                date=data.get("date"),
                data=data.get("data", {}),
                buyer_address=data.get("buyer_address"),
                seller_address=data.get("seller_address"),
                seller_data=data.get("seller_data"),
                reason=data.get("reason"),
                qualifier=data.get("qualifier"),
                xmpt_form=data.get("xmpt_form"),
                accept_status=data.get("accept_status"),
                is_valid=data.get("is_valid", True),
                expire=data.get("expire"),
                person=data.get("person"),
                certificate_approver=data.get("certificate_approver"),
                pdf=data.get("pdf"),
                qrcode=data.get("qrcode"),
                created=data.get("created"),
                modified=data.get("modified"),
                author=data.get("author"),
                modifier=data.get("modifier"),
                permission=data.get("permission"),
            )
            
            # Store in context
            self._store_context("certificates", certificate)
            return certificate
            
        except requests.RequestException as e:
            logger.error(f"Failed to get certificate {certificate_id}: {str(e)}")
            return None
    
    def create_certificate(self, certificate: Certificate) -> Optional[Certificate]:
        """
        Create a new certificate
        
        Args:
            certificate: The Certificate object to create
            
        Returns:
            The created Certificate object if successful, None otherwise
        """
        url = f"{self.base_url}/api/certificates/"
        
        # Prepare data for API request
        data = {
            "buyer": certificate.buyer,
            "date": certificate.date.isoformat() if certificate.date else None,
            "data": certificate.data,
        }
        
        # Add optional fields if present
        if certificate.seller:
            data["seller"] = certificate.seller
        if certificate.buyer_address:
            data["buyer_address"] = certificate.buyer_address
        if certificate.seller_address:
            data["seller_address"] = certificate.seller_address
        if certificate.seller_data:
            data["seller_data"] = certificate.seller_data
        if certificate.reason:
            data["reason"] = str(certificate.reason)
        if certificate.qualifier:
            data["qualifier"] = str(certificate.qualifier)
        if certificate.xmpt_form:
            data["xmpt_form"] = str(certificate.xmpt_form)
        
        try:
            response = self.session.post(url, headers=self._get_headers(), json=data)
            response.raise_for_status()
            
            result = response.json()
            new_certificate = Certificate(
                id=result.get("id"),
                buyer=result.get("buyer"),
                seller=result.get("seller"),
                date=result.get("date"),
                data=result.get("data", {}),
                buyer_address=result.get("buyer_address"),
                seller_address=result.get("seller_address"),
                seller_data=result.get("seller_data"),
                reason=result.get("reason"),
                qualifier=result.get("qualifier"),
                xmpt_form=result.get("xmpt_form"),
                accept_status=result.get("accept_status"),
                is_valid=result.get("is_valid", True),
                expire=result.get("expire"),
                person=result.get("person"),
                certificate_approver=result.get("certificate_approver"),
                pdf=result.get("pdf"),
                qrcode=result.get("qrcode"),
                created=result.get("created"),
                modified=result.get("modified"),
                author=result.get("author"),
                modifier=result.get("modifier"),
                permission=result.get("permission"),
            )
            
            # Store in context
            self._store_context("certificates", new_certificate)
            return new_certificate
            
        except requests.RequestException as e:
            logger.error(f"Failed to create certificate: {str(e)}")
            return None
    
    def list_certificates(self, params: Optional[Dict[str, Any]] = None) -> List[Certificate]:
        """
        List certificates with optional filtering
        
        Args:
            params: Optional query parameters for filtering
            
        Returns:
            A list of Certificate objects
        """
        url = f"{self.base_url}/api/certificates/"
        
        try:
            response = self.session.get(url, headers=self._get_headers(), params=params)
            response.raise_for_status()
            
            data = response.json()
            certificates = []
            
            for item in data.get("results", []):
                certificate = Certificate(
                    id=item.get("id"),
                    buyer=item.get("buyer"),
                    seller=item.get("seller"),
                    date=item.get("date"),
                    data=item.get("data", {}),
                    buyer_address=item.get("buyer_address"),
                    seller_address=item.get("seller_address"),
                    seller_data=item.get("seller_data"),
                    reason=item.get("reason"),
                    qualifier=item.get("qualifier"),
                    xmpt_form=item.get("xmpt_form"),
                    accept_status=item.get("accept_status"),
                    is_valid=item.get("is_valid", True),
                    expire=item.get("expire"),
                    person=item.get("person"),
                    certificate_approver=item.get("certificate_approver"),
                    pdf=item.get("pdf"),
                    qrcode=item.get("qrcode"),
                    created=item.get("created"),
                    modified=item.get("modified"),
                    author=item.get("author"),
                    modifier=item.get("modifier"),
                    permission=item.get("permission"),
                )
                
                # Store in context
                self._store_context("certificates", certificate)
                certificates.append(certificate)
            
            return certificates
            
        except requests.RequestException as e:
            logger.error(f"Failed to list certificates: {str(e)}")
            return []
    
    def update_certificate_status(self, certificate_id: int, accept_status: AcceptStatus, 
                                comments: Optional[str] = None, 
                                customer_number: Optional[str] = None,
                                valid_from: Optional[date] = None, 
                                valid_to: Optional[date] = None) -> bool:
        """
        Update the status of a certificate
        
        Args:
            certificate_id: The ID of the certificate
            accept_status: The new status (PENDING, APPROVED, REJECTED)
            comments: Optional comments about the status change
            customer_number: Optional customer number
            valid_from: Optional valid from date
            valid_to: Optional valid to date
            
        Returns:
            True if the update was successful, False otherwise
        """
        url = f"{self.base_url}/api/certificates/{certificate_id}/update_cert_status/"
        
        data = {"accept_status": accept_status.value}
        
        if comments:
            data["comments"] = comments
        if customer_number:
            data["customer_number"] = customer_number
        if valid_from:
            data["valid_from"] = valid_from.isoformat()
        if valid_to:
            data["valid_to"] = valid_to.isoformat()
        
        try:
            response = self.session.patch(url, headers=self._get_headers(), json=data)
            response.raise_for_status()
            
            # Update context if the certificate is cached
            certificate = self._get_context("certificates", certificate_id)
            if certificate:
                certificate.accept_status = accept_status
                if valid_from:
                    certificate.date = valid_from
                if valid_to:
                    certificate.expire = valid_to
            
            return True
            
        except requests.RequestException as e:
            logger.error(f"Failed to update certificate status: {str(e)}")
            return False
    
    # Document operations
    
    def get_document(self, document_id: int) -> Optional[Document]:
        """
        Get a document by ID
        
        Args:
            document_id: The ID of the document
            
        Returns:
            A Document object if found, None otherwise
        """
        # Check context first
        document = self._get_context("documents", document_id)
        if document:
            return document
        
        url = f"{self.base_url}/api/entity-documents/{document_id}/"
        
        try:
            response = self.session.get(url, headers=self._get_headers())
            response.raise_for_status()
            
            data = response.json()
            document = Document(
                id=data.get("id"),
                entity=data.get("entity"),
                number=data.get("number"),
                date=data.get("date"),
                type=data.get("type"),
                country=data.get("country"),
                state=data.get("state"),
                county=data.get("county"),
                city=data.get("city"),
                valid_to=data.get("valid_to"),
                is_valid=data.get("is_valid", True),
                qrcode=data.get("qrcode"),
                guid=data.get("guid"),
                files=data.get("files", []),
                created=data.get("created"),
                modified=data.get("modified"),
                author=data.get("author"),
                modifier=data.get("modifier"),
                permission=data.get("permission"),
            )
            
            # Store in context
            self._store_context("documents", document)
            return document
            
        except requests.RequestException as e:
            logger.error(f"Failed to get document {document_id}: {str(e)}")
            return None
    
    def create_document(self, document: Document) -> Optional[Document]:
        """
        Create a new document
        
        Args:
            document: The Document object to create
            
        Returns:
            The created Document object if successful, None otherwise
        """
        url = f"{self.base_url}/api/entity-documents/"
        
        # Prepare data for API request
        data = {
            "entity": document.entity,
            "number": document.number,
            "date": document.date.isoformat() if document.date else None,
            "files": document.files,
        }
        
        # Add optional fields if present
        if document.type:
            data["type"] = str(document.type)
        if document.country:
            data["country"] = str(document.country)
        if document.state:
            data["state"] = str(document.state)
        if document.county:
            data["county"] = str(document.county)
        if document.city:
            data["city"] = str(document.city)
        if document.valid_to:
            data["valid_to"] = document.valid_to.isoformat()
        if hasattr(document, 'permission') and document.permission:
            data["permission"] = document.permission.value
        
        try:
            response = self.session.post(url, headers=self._get_headers(), json=data)
            response.raise_for_status()
            
            result = response.json()
            new_document = Document(
                id=result.get("id"),
                entity=result.get("entity"),
                number=result.get("number"),
                date=result.get("date"),
                type=result.get("type"),
                country=result.get("country"),
                state=result.get("state"),
                county=result.get("county"),
                city=result.get("city"),
                valid_to=result.get("valid_to"),
                is_valid=result.get("is_valid", True),
                qrcode=result.get("qrcode"),
                guid=result.get("guid"),
                files=result.get("files", []),
                created=result.get("created"),
                modified=result.get("modified"),
                author=result.get("author"),
                modifier=result.get("modifier"),
                permission=result.get("permission"),
            )
            
            # Store in context
            self._store_context("documents", new_document)
            return new_document
            
        except requests.RequestException as e:
            logger.error(f"Failed to create document: {str(e)}")
            return None
    
    # Address operations
    
    def get_address(self, address_id: int) -> Optional[Address]:
        """
        Get an address by ID
        
        Args:
            address_id: The ID of the address
            
        Returns:
            An Address object if found, None otherwise
        """
        # Check context first
        address = self._get_context("addresses", address_id)
        if address:
            return address
        
        url = f"{self.base_url}/api/entity-addresses/{address_id}/"
        
        try:
            response = self.session.get(url, headers=self._get_headers())
            response.raise_for_status()
            
            data = response.json()
            address = Address(
                id=data.get("id"),
                entity=data.get("entity"),
                type=data.get("type"),
                country=data.get("country"),
                state=data.get("state"),
                city=data.get("city"),
                county=data.get("county"),
                street=data.get("street"),
                building_number=data.get("building_number"),
                apt_suit=data.get("apt_suit"),
                postal_code=data.get("postal_code"),
                is_default=data.get("is_default", False),
                date=data.get("date"),
                valid_to=data.get("valid_to"),
                is_valid=data.get("is_valid", True),
                map_id=data.get("map_id"),
                name=data.get("name"),
                created=data.get("created"),
                modified=data.get("modified"),
                author=data.get("author"),
                modifier=data.get("modifier"),
                permission=data.get("permission"),
            )
            
            # Store in context
            self._store_context("addresses", address)
            return address
            
        except requests.RequestException as e:
            logger.error(f"Failed to get address {address_id}: {str(e)}")
            return None
    
    def create_address(self, address: Address) -> Optional[Address]:
        """
        Create a new address
        
        Args:
            address: The Address object to create
            
        Returns:
            The created Address object if successful, None otherwise
        """
        url = f"{self.base_url}/api/entity-addresses/"
        
        # Prepare data for API request
        data = {
            "entity": address.entity,
            "type": address.type,
        }
        
        # Add optional fields if present
        if address.country:
            data["country"] = str(address.country)
        if address.state:
            data["state"] = str(address.state)
        if address.city:
            data["city"] = str(address.city)
        if address.county:
            data["county"] = address.county
        if address.street:
            data["street"] = address.street
        if address.building_number:
            data["building_number"] = address.building_number
        if address.apt_suit:
            data["apt_suit"] = address.apt_suit
        if address.postal_code:
            data["postal_code"] = address.postal_code
        if address.is_default is not None:
            data["is_default"] = address.is_default
        if address.date:
            data["date"] = address.date.isoformat()
        if address.valid_to:
            data["valid_to"] = address.valid_to.isoformat()
        if address.name:
            data["name"] = address.name
        if hasattr(address, 'permission') and address.permission:
            data["permission"] = address.permission.value
        
        try:
            response = self.session.post(url, headers=self._get_headers(), json=data)
            response.raise_for_status()
            
            result = response.json()
            new_address = Address(
                id=result.get("id"),
                entity=result.get("entity"),
                type=result.get("type"),
                country=result.get("country"),
                state=result.get("state"),
                city=result.get("city"),
                county=result.get("county"),
                street=result.get("street"),
                building_number=result.get("building_number"),
                apt_suit=result.get("apt_suit"),
                postal_code=result.get("postal_code"),
                is_default=result.get("is_default", False),
                date=result.get("date"),
                valid_to=result.get("valid_to"),
                is_valid=result.get("is_valid", True),
                map_id=result.get("map_id"),
                name=result.get("name"),
                created=result.get("created"),
                modified=result.get("modified"),
                author=result.get("author"),
                modifier=result.get("modifier"),
                permission=result.get("permission"),
            )
            
            # Store in context
            self._store_context("addresses", new_address)
            return new_address
            
        except requests.RequestException as e:
            logger.error(f"Failed to create address: {str(e)}")
            return None
    
    # Utility methods
    
    def upload_file(self, file_path: str, file_type: str) -> Optional[Dict[str, Any]]:
        """
        Upload a file to the XMPT API
        
        Args:
            file_path: The path to the file to upload
            file_type: The type of file (image, document, front, back)
            
        Returns:
            The response from the file upload API if successful, None otherwise
        """
        url = f"{self.base_url}/api/files/upload/"
        
        try:
            with open(file_path, 'rb') as f:
                files = {'file': f}
                data = {'type': file_type}
                
                response = self.session.post(url, headers=self._get_headers(), files=files, data=data)
                response.raise_for_status()
                
                return response.json()
                
        except (requests.RequestException, IOError) as e:
            logger.error(f"Failed to upload file: {str(e)}")
            return None
    
    def process_certificates(self, comment: str) -> bool:
        """
        Process certificates using the CereTax transfer system
        
        Args:
            comment: Comment to filter certificates
            
        Returns:
            True if the processing was successful, False otherwise
        """
        url = f"{self.base_url}/api/process-certificates/"
        
        data = {"comment": comment}
        
        try:
            response = self.session.post(url, headers=self._get_headers(), json=data)
            response.raise_for_status()
            
            return True
            
        except requests.RequestException as e:
            logger.error(f"Failed to process certificates: {str(e)}")
            return False
    
    # Reference data methods
    
    def get_countries(self, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Get list of countries
        
        Args:
            params: Optional query parameters for filtering
            
        Returns:
            List of country objects
        """
        url = f"{self.base_url}/api/countries/"
        
        try:
            response = self.session.get(url, headers=self._get_headers(), params=params)
            response.raise_for_status()
            
            data = response.json()
            return data.get("results", [])
            
        except requests.RequestException as e:
            logger.error(f"Failed to get countries: {str(e)}")
            return []
    
    def get_states(self, country_id: Optional[UUID] = None) -> List[Dict[str, Any]]:
        """
        Get list of states
        
        Args:
            country_id: Optional country UUID to filter states by country
            
        Returns:
            List of state objects
        """
        url = f"{self.base_url}/api/states/"
        params = {}
        
        if country_id:
            params["country"] = str(country_id)
        
        try:
            response = self.session.get(url, headers=self._get_headers(), params=params)
            response.raise_for_status()
            
            data = response.json()
            return data.get("results", [])
            
        except requests.RequestException as e:
            logger.error(f"Failed to get states: {str(e)}")
            return []
    
    def get_cities(self, state_id: Optional[UUID] = None, country_id: Optional[UUID] = None) -> List[Dict[str, Any]]:
        """
        Get list of cities
        
        Args:
            state_id: Optional state UUID to filter cities by state
            country_id: Optional country UUID to filter cities by country
            
        Returns:
            List of city objects
        """
        url = f"{self.base_url}/api/cities/"
        params = {}
        
        if state_id:
            params["state"] = str(state_id)
        if country_id:
            params["country"] = str(country_id)
        
        try:
            response = self.session.get(url, headers=self._get_headers(), params=params)
            response.raise_for_status()
            
            data = response.json()
            return data.get("results", [])
            
        except requests.RequestException as e:
            logger.error(f"Failed to get cities: {str(e)}")
            return []
    
    def get_document_types(self, person_type: PersonType) -> List[Dict[str, Any]]:
        """
        Get list of document types
        
        Args:
            person_type: Type of person (PHYSICAL_PERSON or LEGAL_ENTITY)
            
        Returns:
            List of document type objects
        """
        url = f"{self.base_url}/api/document-types/"
        params = {"person_type": person_type.value}
        
        try:
            response = self.session.get(url, headers=self._get_headers(), params=params)
            response.raise_for_status()
            
            return response.json()
            
        except requests.RequestException as e:
            logger.error(f"Failed to get document types: {str(e)}")
            return []
    
    def get_forms(self, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Get list of forms
        
        Args:
            params: Optional query parameters for filtering
            
        Returns:
            List of form objects
        """
        url = f"{self.base_url}/api/forms/"
        
        try:
            response = self.session.get(url, headers=self._get_headers(), params=params)
            response.raise_for_status()
            
            data = response.json()
            return data.get("results", [])
            
        except requests.RequestException as e:
            logger.error(f"Failed to get forms: {str(e)}")
            return []
    
    def get_reasons(self, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Get list of reasons
        
        Args:
            params: Optional query parameters for filtering
            
        Returns:
            List of reason objects
        """
        url = f"{self.base_url}/api/reasons/"
        
        try:
            response = self.session.get(url, headers=self._get_headers(), params=params)
            response.raise_for_status()
            
            return response.json()
            
        except requests.RequestException as e:
            logger.error(f"Failed to get reasons: {str(e)}")
            return []
    
    def get_qualifiers(self, reason_id: Optional[UUID] = None) -> List[Dict[str, Any]]:
        """
        Get list of qualifiers
        
        Args:
            reason_id: Optional reason UUID to filter qualifiers by reason
            
        Returns:
            List of qualifier objects
        """
        url = f"{self.base_url}/api/qualifiers/"
        params = {}
        
        if reason_id:
            params["reason"] = str(reason_id)
        
        try:
            response = self.session.get(url, headers=self._get_headers(), params=params)
            response.raise_for_status()
            
            return response.json()
            
        except requests.RequestException as e:
            logger.error(f"Failed to get qualifiers: {str(e)}")
            return []


# Example usage:
if __name__ == "__main__":
    # Initialize the MCP client
    mcp = XMPTModelContextProtocol(base_url="https://service.xmpt.us")
    
    # Login
    mcp.login(username="your_username", password="your_password")
    
    # Get an entity
    entity = mcp.get_entity(entity_id=1)
    if entity:
        print(f"Entity: {entity.name}")
    
    # Create a certificate
    certificate = Certificate(
        buyer=entity.id,
        date=date.today(),
        data={"purpose": "Testing certificate creation"},
        reason=UUID("00000000-0000-0000-0000-000000000000"),  # Replace with actual UUID
    )
    
    created_certificate = mcp.create_certificate(certificate)
    if created_certificate:
        print(f"Certificate created with ID: {created_certificate.id}")
    
    # Logout
    mcp.logout()
