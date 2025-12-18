#!/usr/bin/env python3
"""
Example usage of the XMPT Model Context Protocol
"""

import json
from datetime import date, datetime, timedelta
from uuid import UUID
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

# Configuration
BASE_URL = "https://service.xmpt.us"
USERNAME = "your_username"
PASSWORD = "your_password"

def main():
    # Initialize MCP client
    print("Initializing XMPT Model Context Protocol client...")
    mcp = XMPTModelContextProtocol(base_url=BASE_URL)
    
    # Login
    print("Logging in...")
    if not mcp.login(username=USERNAME, password=PASSWORD):
        print("Login failed. Exiting.")
        return
    
    print("Login successful!")
    
    # Get entities
    print("\nGetting entities...")
    entities = mcp.list_entities(params={"length": 5})
    
    if not entities:
        print("No entities found or error occurred.")
        return
    
    print(f"Found {len(entities)} entities:")
    for entity in entities:
        print(f"  - {entity.id}: {entity.name} ({entity.type})")
    
    # Select first entity
    entity = entities[0]
    print(f"\nSelected entity: {entity.name} (ID: {entity.id})")
    
    # Get entity's addresses
    print("\nGetting addresses for this entity...")
    addresses_response = mcp.session.get(
        f"{BASE_URL}/api/entity-addresses/",
        params={"entity": entity.id},
        headers=mcp._get_headers()
    )
    
    if addresses_response.status_code == 200:
        addresses_data = addresses_response.json()
        addresses = addresses_data.get("results", [])
        print(f"Found {len(addresses)} addresses:")
        for address in addresses:
            address_id = address.get("id")
            address_obj = mcp.get_address(address_id)
            if address_obj:
                print(f"  - {address_obj.id}: {address_obj.street}, {address_obj.city}")
    else:
        print("Failed to get addresses.")
    
    # Get entity's documents
    print("\nGetting documents for this entity...")
    documents_response = mcp.session.get(
        f"{BASE_URL}/api/entity-documents/",
        params={"entity": entity.id},
        headers=mcp._get_headers()
    )
    
    if documents_response.status_code == 200:
        documents_data = documents_response.json()
        documents = documents_data.get("results", [])
        print(f"Found {len(documents)} documents:")
        for document in documents:
            document_id = document.get("id")
            document_obj = mcp.get_document(document_id)
            if document_obj:
                print(f"  - {document_obj.id}: {document_obj.number}")
    else:
        print("Failed to get documents.")
    
    # List available certificate forms
    print("\nGetting available forms...")
    forms = mcp.get_forms()
    if forms:
        print(f"Found {len(forms)} forms:")
        for form in forms[:3]:  # Show first 3 forms
            print(f"  - {form.get('id')}: {form.get('code')}")
    else:
        print("No forms found or error occurred.")
    
    # List reasons for certificates
    print("\nGetting certificate reasons...")
    reasons = mcp.get_reasons()
    if reasons:
        print(f"Found {len(reasons)} reasons:")
        for reason in reasons[:3]:  # Show first 3 reasons
            print(f"  - {reason.get('id')}: {reason.get('name')}")
            
        # Use the first reason for our example
        selected_reason = reasons[0]
        reason_id = UUID(selected_reason.get('id'))
        print(f"\nSelected reason: {selected_reason.get('name')} (ID: {reason_id})")
        
        # Get qualifiers for this reason
        print("\nGetting qualifiers for this reason...")
        qualifiers = mcp.get_qualifiers(reason_id=reason_id)
        if qualifiers:
            print(f"Found {len(qualifiers)} qualifiers:")
            for qualifier in qualifiers[:3]:  # Show first 3 qualifiers
                print(f"  - {qualifier.get('id')}: {qualifier.get('name')}")
            
            # Use the first qualifier for our example
            if qualifiers:
                selected_qualifier = qualifiers[0]
                qualifier_id = UUID(selected_qualifier.get('id'))
                print(f"\nSelected qualifier: {selected_qualifier.get('name')} (ID: {qualifier_id})")
        else:
            print("No qualifiers found or error occurred.")
            qualifier_id = None
    else:
        print("No reasons found or error occurred.")
        reason_id = None
        qualifier_id = None
    
    # Create a certificate (if we have the necessary data)
    if entity and reason_id:
        print("\nCreating a test certificate...")
        
        # Create certificate
        certificate = Certificate(
            buyer=entity.id,
            date=date.today(),
            data={
                "purpose": "Test certificate",
                "items": [
                    {"id": 1, "name": "Item 1", "quantity": 5},
                    {"id": 2, "name": "Item 2", "quantity": 10}
                ]
            },
            reason=reason_id,
            qualifier=qualifier_id
        )
        
        created_certificate = mcp.create_certificate(certificate)
        if created_certificate:
            print(f"Certificate created successfully with ID: {created_certificate.id}")
            
            # Update certificate status
            print("\nUpdating certificate status...")
            if mcp.update_certificate_status(
                certificate_id=created_certificate.id,
                accept_status=AcceptStatus.APPROVED,
                comments="Approved via MCP test",
                valid_from=date.today(),
                valid_to=date.today() + timedelta(days=365)
            ):
                print("Certificate status updated successfully.")
            else:
                print("Failed to update certificate status.")
        else:
            print("Failed to create certificate.")
    else:
        print("\nSkipping certificate creation due to missing data.")
    
    # Get certificates
    print("\nListing certificates...")
    certificates = mcp.list_certificates(params={"length": 5})
    if certificates:
        print(f"Found {len(certificates)} certificates:")
        for cert in certificates:
            print(f"  - {cert.id}: Created on {cert.date}, Status: {cert.accept_status}")
    else:
        print("No certificates found or error occurred.")
    
    # Logout
    print("\nLogging out...")
    if mcp.logout():
        print("Logout successful.")
    else:
        print("Logout failed.")


if __name__ == "__main__":
    main()
