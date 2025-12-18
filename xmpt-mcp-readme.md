# XMPT Model Context Protocol (MCP)

A Python client library that implements the Model Context Protocol pattern for the XMPT REST API. This MCP client provides a standardized interface for interacting with the XMPT API while maintaining context across operations.

## Overview

The Model Context Protocol is a design pattern that helps maintain context and relationships between API resources. It provides a more intuitive and efficient approach to working with REST APIs by:

1. **Preserving Context**: The MCP client maintains context across API calls, reducing the need for redundant API requests.
2. **Standardized Interface**: It provides a consistent interface for interacting with the API resources.
3. **Type Safety**: Data models are defined as dataclasses, providing type hints and better code completion.
4. **Simplified Authentication**: Authentication is handled transparently by the client.

## Installation

```bash
pip install xmpt-mcp
```

## Usage

### Initialization and Authentication

```python
from xmpt_mcp import XMPTModelContextProtocol

# Initialize the MCP client
mcp = XMPTModelContextProtocol(base_url="https://service.xmpt.us")

# Login
mcp.login(username="your_username", password="your_password")

# Use the client...

# Logout when done
mcp.logout()
```

### Working with Entities

```python
from xmpt_mcp import Entity, PersonType

# Get an entity by ID
entity = mcp.get_entity(entity_id=123)
if entity:
    print(f"Entity: {entity.name}, Type: {entity.type}")

# List entities with optional filtering
entities = mcp.list_entities(params={"type": "legal_entity", "search": "acme"})
for entity in entities:
    print(f"Entity: {entity.name}, Type: {entity.type}")
```

### Working with Certificates

```python
from xmpt_mcp import Certificate, AcceptStatus
from datetime import date
from uuid import UUID

# Create a certificate
certificate = Certificate(
    buyer=123,  # Entity ID
    date=date.today(),
    data={"purpose": "Testing certificate creation"},
    reason=UUID("00000000-0000-0000-0000-000000000000"),  # Replace with actual UUID
)

created_certificate = mcp.create_certificate(certificate)
if created_certificate:
    print(f"Certificate created with ID: {created_certificate.id}")

# Update certificate status
mcp.update_certificate_status(
    certificate_id=created_certificate.id,
    accept_status=AcceptStatus.APPROVED,
    comments="Approved via MCP",
)

# List certificates
certificates = mcp.list_certificates()
for cert in certificates:
    print(f"Certificate {cert.id}: Status = {cert.accept_status}")
```

### Working with Documents

```python
from xmpt_mcp import Document
from datetime import date

# Create a document
document = Document(
    entity=123,  # Entity ID
    number="DOC-123",
    date=date.today(),
    type=UUID("00000000-0000-0000-0000-000000000000"),  # Replace with actual UUID
    files=[456, 789],  # File IDs
)

created_document = mcp.create_document(document)
if created_document:
    print(f"Document created with ID: {created_document.id}")

# Get a document
document = mcp.get_document(document_id=456)
if document:
    print(f"Document: {document.number}, Date: {document.date}")
```

### Working with Addresses

```python
from xmpt_mcp import Address
from datetime import date

# Create an address
address = Address(
    entity=123,  # Entity ID
    type="office",
    country=UUID("00000000-0000-0000-0000-000000000000"),  # Replace with actual UUID
    state=UUID("00000000-0000-0000-0000-000000000000"),  # Replace with actual UUID
    city=UUID("00000000-0000-0000-0000-000000000000"),  # Replace with actual UUID
    street="123 Main St",
    postal_code="12345",
    is_default=True,
)

created_address = mcp.create_address(address)
if created_address:
    print(f"Address created with ID: {created_address.id}")

# Get an address
address = mcp.get_address(address_id=789)
if address:
    print(f"Address: {address.street}, {address.city}")
```

### Reference Data Methods

```python
# Get countries
countries = mcp.get_countries()
for country in countries:
    print(f"Country: {country['name']} ({country['alpha2']})")

# Get states for a country
states = mcp.get_states(country_id=UUID("00000000-0000-0000-0000-000000000000"))
for state in states:
    print(f"State: {state['name']} ({state['alpha2']})")

# Get document types
document_types = mcp.get_document_types(person_type=PersonType.LEGAL_ENTITY)
for doc_type in document_types:
    print(f"Document Type: {doc_type['name']} ({doc_type['code']})")
```

## Data Models

The MCP client uses Python dataclasses to represent API resources:

- `ModelContext`: Base class for all context objects
- `Entity`: Represents an XMPT entity (legal entity or person)
- `Person`: Represents an individual person
- `Address`: Represents a physical address
- `Document`: Represents a document or identifier
- `Certificate`: Represents an exemption certificate

## Error Handling

The MCP client logs errors using the Python `logging` module. You can configure the logging level and handlers as needed:

```python
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("XMPT-MCP")
```

## Enumerations

The MCP client provides several enumerations for use with API resources:

- `AcceptStatus`: Status of a certificate (PENDING, APPROVED, REJECTED)
- `PersonType`: Type of person (PHYSICAL_PERSON, LEGAL_ENTITY)
- `PermissionLevel`: Permission level for resources (PUBLIC, PROTECTED, PRIVATE)
- `MemberRole`: Role of a member in an entity (OWNER, MEMBER, APPROVER)

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
