from supabase_client import supabase

response = supabase.table("code_chunks").select("*").limit(1).execute()

print("Database connection successful!")
print("Response:", response.data)