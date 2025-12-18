# XMPT Agent

An intelligent agent for interacting with the XMPT API through the Model Context Protocol (MCP).

## Overview

The XMPT Agent provides a higher-level, task-focused interface for working with the XMPT API. It builds on top of the Model Context Protocol (MCP) client to automate common workflows and provide business intelligence capabilities.

Key features:

1. **Automated Authentication**: Handles login/session management transparently, including session reuse.
2. **Reference Data Caching**: Loads and caches reference data (countries, document types, etc.) for improved performance.
3. **Entity Management**: Search, create, and update entities with related objects (addresses, documents).
4. **Certificate Operations**: Create, search, and bulk approve certificates.
5. **Business Intelligence**: Monitor expiring certificates, track certificate activity.
6. **Command-line Interface**: Run common operations from the command line.

## Installation

```bash
pip install xmpt-agent
```

## Configuration

Create a configuration file (`config.json`) with the following structure:

```json
{
  "base_url": "https://service.xmpt.us",
  "username": "your_username",
  "password": "your_password"
}
```

Additional configuration options are available for customizing the agent's behavior.

## Usage

### Basic Usage

```python
from xmpt_agent import XMPTAgent

# Initialize the agent
agent = XMPTAgent(config_path="config.json")

# Authenticate (happens automatically for most operations)
agent.authenticate()

# Load reference data
agent.load_reference_data()

# Find entities by name
entities = agent.find_entity_by_name("Acme Corp")
for entity in entities:
    print(f"Entity: {entity.name} (ID: {entity.id})")

# Get comprehensive entity details
entity_details = agent.get_entity_details(entity_id=123)
print(f"Entity has {len(entity_details['addresses'])} addresses")
print(f"Entity has {len(entity_details['documents'])} documents")
print(f"Entity has presented {len(entity_details['certificates']['presented'])} certificates")
print(f"Entity has received {len(entity_details['certificates']['received'])} certificates")

# Clean up
agent.close()
```

### Creating Entities and Documents

```python
# Create a new entity with address and document
entity_id = agent.create_entity_with_details({
    "name": "New Company LLC",
    "email": "contact@newcomp.com",
    "business_name": "New Company LLC",
    "address": {
        "type": "office",
        "country": "00000000-0000-0000-0000-000000000000",  # Replace with actual UUID
        "state": "00000000-0000-0000-0000-000000000000",    # Replace with actual UUID
        "city": "00000000-0000-0000-0000-000000000000",     # Replace with actual UUID
        "street": "123 Main St",
        "postal_code": "12345"
    },
    "documents": [
        {
            "number": "EIN-123456789",
            "date": "2023-01-01",
            "type": "00000000-0000-0000-0000-000000000000", # Replace with actual UUID
            "country": "00000000-0000-0000-0000-000000000000", # Replace with actual UUID
            "files": [456, 789]  # File IDs from previous uploads
        }
    ]
})

if entity_id:
    print(f"Entity created with ID: {entity_id}")
```

### Certificate Operations

```python
# Create a certificate
certificate = agent.create_certificate({
    "buyer": 123,  # Entity ID
    "seller": 456,  # Entity ID
    "date": "2023-01-01",
    "buyer_address": 789,  # Address ID
    "seller_address": 234,  # Address ID
    "reason": "00000000-0000-0000-0000-000000000000",  # Replace with actual UUID
    "qualifier": "00000000-0000-0000-0000-000000000000",  # Replace with actual UUID
    "data": {
        "purpose": "Test certificate",
        "items": [
            {"id": 1, "name": "Item 1", "quantity": 5},
            {"id": 2, "name": "Item 2", "quantity": 10}
        ]
    }
})

if certificate:
    print(f"Certificate created with ID: {certificate.id}")

# Search certificates
certificates = agent.search_certificates({
    "buyer": 123,  # Entity ID
    "search": "test",
    "length": 10
})
print(f"Found {len(certificates)} certificates")

# Bulk approve certificates
success, failures = agent.bulk_approve_certificates(
    certificate_ids=[1, 2, 3, 4, 5],
    valid_from="2023-01-01",
    valid_to="2024-01-01"
)
print(f"Approved {success} certificates, {failures} failures")
```

### Business Intelligence

```python
# Monitor expiring certificates
expiring = agent.monitor_expiring_certificates(days_before=30)
print(f"Found {len(expiring)} certificates expiring in the next 30 days")

# Get certificate activity
activity = agent.get_certificate_activity(days_back=90)
print(f"In the last 90 days:")
print(f"  Created: {activity['created_in_period']}")
print(f"  Approved: {activity['by_status']['approved']}")
print(f"  Rejected: {activity['by_status']['rejected']}")
print(f"  Pending: {activity['by_status']['pending']}")
```

## Command-line Interface

The agent provides a command-line interface for common operations:

```bash
# Authenticate
python -m xmpt_agent --action authenticate

# Search for entities
python -m xmpt_agent --action entity-search --params '{"query": "Acme Corp"}'

# Search for certificates
python -m xmpt_agent --action certificate-search --params '{"buyer": 123, "search": "test"}'

# Monitor expiring certificates
python -m xmpt_agent --action expiring-certificates --params '{"days": 30}'

# Get certificate activity
python -m xmpt_agent --action certificate-activity --params '{"days": 90}'

# Load reference data
python -m xmpt_agent --action load-reference-data
```

## Advanced Configuration

The agent supports additional configuration options:

```json
{
  "base_url": "https://service.xmpt.us",
  "username": "your_username",
  "password": "your_password",
  
  "default_expiration_alert_days": 30,
  "auto_refresh_reference_data": true,
  "log_level": "INFO",
  
  "enable_certificate_sync": false,
  "certificate_sync_interval_hours": 24,
  "integration_endpoints": {
    "ceretax": {
      "enabled": false,
      "api_key": null,
      "endpoint": null
    }
  }
}
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the LICENSE file for details.