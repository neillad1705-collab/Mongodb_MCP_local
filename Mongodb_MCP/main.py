from fastmcp import FastMCP
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware import Middleware
from pymongo import MongoClient
from bson import json_util
import json
import os

# --------------------------
# Setup
# --------------------------
load_dotenv()
os.environ["DANGEROUSLY_OMIT_AUTH"] = "true"  # 🚨 Disable MCP Inspector Auth (Local Only)

mcp = FastMCP(name="MongoDB MCP")

# --------------------------
# Global Mongo Client
# --------------------------
mongo_client = None

# --------------------------
# Helper Functions
# --------------------------
def get_client():
    """Get or create a global MongoDB client with extended timeouts."""
    global mongo_client
    if mongo_client is None:
        uri = os.getenv("MONGO_URI")
        mongo_client = MongoClient(
            uri,
            socketTimeoutMS=300000,   # 5 mins (allow long queries)
            connectTimeoutMS=60000,   # 1 min (connect)
            serverSelectionTimeoutMS=60000  # 1 min (server selection)
        )
    return mongo_client

def to_json(data):
    """Convert BSON data to JSON serializable format."""
    return json.loads(json_util.dumps(data))

# --------------------------
# Tools
# --------------------------

@mcp.tool()
def connect(uri: str = None) -> str:
    """Connect to a MongoDB instance."""
    global mongo_client
    uri = uri or os.getenv("MONGO_URI")
    mongo_client = MongoClient(uri)
    return f"✅ Connected to MongoDB at {uri}"

@mcp.tool()
def list_databases() -> list:
    """List all databases for a MongoDB connection."""
    client = get_client()
    return client.list_database_names()

@mcp.tool()
def list_collections(database: str) -> list:
    """List all collections for a given database."""
    client = get_client()
    db = client[database]
    return db.list_collection_names()

@mcp.tool()
def find(database: str, collection: str, query: dict = {}, limit: int = 10) -> list:
    """Run a find query against a MongoDB collection."""
    client = get_client()
    coll = client[database][collection]
    docs = list(coll.find(query).limit(limit))
    return to_json(docs)

@mcp.tool()
def aggregate(database: str, collection: str, pipeline: list) -> list:
    """Run an aggregation against a MongoDB collection."""
    client = get_client()
    coll = client[database][collection]
    result = list(coll.aggregate(pipeline))
    return to_json(result)

@mcp.tool()
def count(database: str, collection: str, query: dict = {}) -> int:
    """Get the number of documents in a MongoDB collection."""
    client = get_client()
    coll = client[database][collection]
    return coll.count_documents(query)

@mcp.tool()
def insert_one(database: str, collection: str, document: dict) -> str:
    """Insert a single document into a MongoDB collection."""
    client = get_client()
    coll = client[database][collection]
    result = coll.insert_one(document)
    return f"✅ Inserted document with _id: {result.inserted_id}"

@mcp.tool()
def insert_many(database: str, collection: str, documents: list) -> str:
    """Insert multiple documents into a MongoDB collection."""
    client = get_client()
    coll = client[database][collection]
    result = coll.insert_many(documents)
    return f"✅ Inserted {len(result.inserted_ids)} documents"

@mcp.tool()
def update_one(database: str, collection: str, filter: dict, update: dict) -> str:
    """Update a single document in a MongoDB collection."""
    client = get_client()
    coll = client[database][collection]
    result = coll.update_one(filter, {"$set": update})
    return f"✅ Matched {result.matched_count}, Modified {result.modified_count}"

@mcp.tool()
def update_many(database: str, collection: str, filter: dict, update: dict) -> str:
    """Update multiple documents in a MongoDB collection."""
    client = get_client()
    coll = client[database][collection]
    result = coll.update_many(filter, {"$set": update})
    return f"✅ Matched {result.matched_count}, Modified {result.modified_count}"

@mcp.tool()
def delete_one(database: str, collection: str, filter: dict) -> str:
    """Delete a single document from a MongoDB collection."""
    client = get_client()
    coll = client[database][collection]
    result = coll.delete_one(filter)
    return f"🗑️ Deleted {result.deleted_count} document"

@mcp.tool()
def delete_many(database: str, collection: str, filter: dict) -> str:
    """Delete multiple documents from a MongoDB collection."""
    client = get_client()
    coll = client[database][collection]
    result = coll.delete_many(filter)
    return f"🗑️ Deleted {result.deleted_count} documents"

@mcp.tool()
def create_index(database: str, collection: str, field: str, unique: bool = False) -> str:
    """Create an index for a MongoDB collection."""
    client = get_client()
    coll = client[database][collection]
    index_name = coll.create_index([(field, 1)], unique=unique)
    return f"✅ Created index: {index_name}"

@mcp.tool()
def rename_collection(database: str, old_name: str, new_name: str) -> str:
    """Rename a MongoDB collection."""
    client = get_client()
    db = client[database]
    db[old_name].rename(new_name)
    return f"✅ Renamed collection {old_name} → {new_name}"

@mcp.tool()
def drop_collection(database: str, collection: str) -> str:
    """Remove a collection from a MongoDB database."""
    client = get_client()
    db = client[database]
    db.drop_collection(collection)
    return f"🗑️ Dropped collection '{collection}'"

@mcp.tool()
def drop_database(database: str) -> str:
    """Remove a MongoDB database."""
    client = get_client()
    client.drop_database(database)
    return f"🗑️ Dropped database '{database}'"

@mcp.tool()
def db_stats(database: str) -> dict:
    """Return statistics about a MongoDB database."""
    client = get_client()
    return client[database].command("dbstats")

@mcp.tool()
def collection_indexes(database: str, collection: str) -> list:
    """Describe the indexes for a collection."""
    client = get_client()
    coll = client[database][collection]
    return to_json(list(coll.list_indexes()))

@mcp.tool()
def collection_storage_size(database: str, collection: str) -> float:
    """Get the size of a collection in MB."""
    client = get_client()
    stats = client[database].command("collstats", collection)
    return round(stats["size"] / (1024 * 1024), 2)

# --------------------------
# Run MCP Server with extended timeout
# --------------------------
if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8000,
        middleware=[
            Middleware(
                CORSMiddleware,
                allow_origins=["*"],
                allow_credentials=True,
                allow_methods=["*"],
                allow_headers=["*"],
            ),
        ],
    )
