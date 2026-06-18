# ERP Rebuild Notes

Timestamp: 20260618-143125

Decision:
- Rebuild ERP as a new Meridian-style portfolio app.
- Use red accent theme instead of HR blue.
- Preserve legacy frontend under deprecated/legacy-erp-20260618-143125/frontend.
- Keep app/backend in place as legacy reference for now.

Legacy backend status:
present-retained-as-legacy-reference

Target architecture:
teemails.com/ERP
→ Cloudflare/Astro proxy
→ independent Azure ERP App Service
→ ERP event API
→ Azure Data Lake raw/apps/erp/events
→ later Snowflake/dbt/Power BI
