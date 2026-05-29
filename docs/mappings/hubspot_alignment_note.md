# HubSpot Alignment Note

HubSpot remains an external SaaS/free-trial source. This repo should not implement HubSpot extraction, credentials, or downstream warehouse models.

## Expected HubSpot Company Fields

| HubSpot field | Future mapping |
|---|---|
| `hs_object_id` | HubSpot source company key |
| `name` | Candidate match to ERP `netsuite.customers.customer_name` |
| `domain` | Secondary company/account match key |
| `industry` | Customer/account segmentation |
| `lifecyclestage` | Lead/customer lifecycle |
| `createdate`, `hs_lastmodifieddate` | Source metadata/watermarks |
| `hubspot_owner_id` | Future owner-to-HR-worker bridge |

## Expected HubSpot Contact Fields

| HubSpot field | Future mapping |
|---|---|
| `hs_object_id` | HubSpot contact key |
| `email` | Contact identity key |
| `firstname`, `lastname` | Contact attributes |
| `associatedcompanyid` | Company/account relationship |
| `hubspot_owner_id` | Future HR worker owner mapping |
| `createdate`, `lastmodifieddate` | Source metadata/watermarks |

## Expected HubSpot Deal Fields

| HubSpot field | Future mapping |
|---|---|
| `hs_object_id` | HubSpot deal key |
| `dealname` | Opportunity/deal descriptor |
| `dealstage` | Pipeline stage |
| `pipeline` | Pipeline key |
| `amount` | Revenue/opportunity amount |
| `closedate` | Close period alignment |
| `associatedcompanyid` | ERP customer/account alignment |
| `hubspot_owner_id` | Future HR worker owner mapping |

## Matching Strategy

1. Match HubSpot companies to ERP customers first by a curated cross-reference table.
2. Use normalized `name` and `domain` as candidate match inputs, not as guaranteed keys.
3. Map HubSpot contacts to companies, then to ERP customer/account context.
4. Map HubSpot owners to HR workers later using email or an explicit owner crosswalk.
5. Keep HubSpot keys source-native; EDW surrogate keys are created downstream.
