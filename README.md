# sap-scope-item-parser
SAP Scope Item Parser - The app focus on extracting SAP Solution Process - a presales-oriented SAP S/4HANA Public Cloud estimation assistant.

## Deployment

This app is deployed to Streamlit Community Cloud.

Required secrets:

- Supabase URL
- Supabase service role key
- OpenAI API key
- Neo4j URI / username / password
- Streamlit authenticator cookie secret

The app uses Streamlit-Authenticator for MVP user login. User profiles, roles, and project memberships are stored in Supabase.

Long-running jobs should be run carefully in Streamlit Cloud. External worker deployment is planned for a later stage.