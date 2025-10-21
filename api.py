"""
FastAPI REST API for QdrantLoinc.

Provides endpoints for searching LOINC codes, viewing details, and managing collections.
"""
import logging
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import ollama
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

import config

# Setup logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global clients
ollama_client = None
qdrant_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources."""
    global ollama_client, qdrant_client

    # Startup
    logger.info("Initializing API clients...")
    try:
        ollama_client = ollama.Client(host=config.OLLAMA_HOST)
        qdrant_client = QdrantClient(host=config.QDRANT_HOST, port=config.QDRANT_PORT)
        logger.info("API clients initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize clients: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down API...")


# Create FastAPI app
app = FastAPI(
    title="QdrantLoinc API",
    description="Semantic search and management API for LOINC codes",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models
class LoincCode(BaseModel):
    """LOINC code information."""
    loinc_code: str = Field(..., description="LOINC code identifier")
    fully_specified_name: str = Field(..., description="Full name of the LOINC term")
    component: str = Field(..., description="Component measured")
    property: str = Field(..., description="Property type")
    time: str = Field(..., description="Time aspect")
    system: str = Field(..., description="System or specimen type")
    scale: str = Field(..., description="Scale of measurement")
    method: str = Field(..., description="Measurement method")
    score: Optional[float] = Field(None, description="Similarity score for search results")


class SearchRequest(BaseModel):
    """Search request parameters."""
    query: str = Field(..., description="Natural language search query", min_length=1)
    limit: int = Field(10, description="Maximum number of results", ge=1, le=100)
    min_score: float = Field(0.7, description="Minimum similarity score", ge=0.0, le=1.0)


class SearchResponse(BaseModel):
    """Search response with results."""
    query: str = Field(..., description="Original search query")
    results: List[LoincCode] = Field(..., description="List of matching LOINC codes")
    count: int = Field(..., description="Number of results returned")


class LoincList(BaseModel):
    """LOINC code collection/list."""
    name: str = Field(..., description="Name of the list")
    description: Optional[str] = Field(None, description="Description of the list")
    codes: List[str] = Field(default_factory=list, description="List of LOINC codes")


class LoincListCreate(BaseModel):
    """Request to create a new LOINC list."""
    name: str = Field(..., description="Name of the list", min_length=1)
    description: Optional[str] = Field(None, description="Description of the list")


class AddToListRequest(BaseModel):
    """Request to add codes to a list."""
    codes: List[str] = Field(..., description="LOINC codes to add", min_items=1)


# In-memory storage for lists (replace with database in production)
loinc_lists = {}


# Helper functions
def get_embedding(text: str) -> List[float]:
    """Generate embedding for search query."""
    try:
        response = ollama_client.embed(
            model=config.OLLAMA_MODEL,
            input=text
        )
        return response["embedding"]
    except Exception as e:
        logger.error(f"Failed to generate embedding: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate embedding")


def payload_to_loinc_code(payload: dict, score: Optional[float] = None) -> LoincCode:
    """Convert Qdrant payload to LoincCode model."""
    return LoincCode(
        loinc_code=payload.get("LOINC code", ""),
        fully_specified_name=payload.get("Fully-Specified Name", ""),
        component=payload.get("Component", ""),
        property=payload.get("Property", ""),
        time=payload.get("Time", ""),
        system=payload.get("System", ""),
        scale=payload.get("Scale", ""),
        method=payload.get("Method", ""),
        score=score
    )


# API Endpoints

@app.get("/", tags=["General"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": "QdrantLoinc API",
        "version": "1.0.0",
        "description": "Semantic search API for LOINC codes",
        "endpoints": {
            "search": "/api/search",
            "get_code": "/api/codes/{loinc_code}",
            "lists": "/api/lists",
            "health": "/health"
        }
    }


@app.get("/health", tags=["General"])
async def health_check():
    """Health check endpoint."""
    try:
        # Check Qdrant connection
        collections = qdrant_client.get_collections()
        collection_exists = any(c.name == config.QDRANT_COLLECTION_NAME for c in collections.collections)

        # Check Ollama connection
        ollama_client.list()

        return {
            "status": "healthy",
            "services": {
                "qdrant": "connected",
                "ollama": "connected",
                "collection_exists": collection_exists
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")


@app.post("/api/search", response_model=SearchResponse, tags=["Search"])
async def search_loinc(request: SearchRequest):
    """
    Search for LOINC codes using natural language query.

    Performs semantic search using vector embeddings to find relevant LOINC codes.
    """
    try:
        logger.info(f"Search query: '{request.query}' (limit={request.limit}, min_score={request.min_score})")

        # Generate embedding for query
        query_vector = get_embedding(request.query)

        # Search in Qdrant
        search_results = qdrant_client.search(
            collection_name=config.QDRANT_COLLECTION_NAME,
            query_vector=query_vector,
            limit=request.limit,
            score_threshold=request.min_score
        )

        # Convert results to LoincCode models
        results = [
            payload_to_loinc_code(hit.payload, score=hit.score)
            for hit in search_results
        ]

        logger.info(f"Found {len(results)} results")

        return SearchResponse(
            query=request.query,
            results=results,
            count=len(results)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.get("/api/codes/{loinc_code}", response_model=LoincCode, tags=["Codes"])
async def get_loinc_code(loinc_code: str):
    """
    Get details for a specific LOINC code.

    Retrieves detailed information about a LOINC code by its identifier.
    """
    try:
        logger.info(f"Fetching LOINC code: {loinc_code}")

        # Search for exact match
        results = qdrant_client.scroll(
            collection_name=config.QDRANT_COLLECTION_NAME,
            scroll_filter=Filter(
                must=[
                    FieldCondition(
                        key="LOINC code",
                        match=MatchValue(value=loinc_code)
                    )
                ]
            ),
            limit=1
        )

        if not results[0]:
            raise HTTPException(status_code=404, detail=f"LOINC code '{loinc_code}' not found")

        payload = results[0][0].payload
        return payload_to_loinc_code(payload)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch LOINC code: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch code: {str(e)}")


@app.get("/api/codes", response_model=List[LoincCode], tags=["Codes"])
async def list_codes(
    limit: int = Query(10, ge=1, le=100, description="Maximum number of codes to return"),
    offset: int = Query(0, ge=0, description="Number of codes to skip")
):
    """
    List LOINC codes with pagination.

    Returns a paginated list of LOINC codes from the database.
    """
    try:
        logger.info(f"Listing codes (limit={limit}, offset={offset})")

        results = qdrant_client.scroll(
            collection_name=config.QDRANT_COLLECTION_NAME,
            limit=limit,
            offset=offset
        )

        codes = [payload_to_loinc_code(point.payload) for point in results[0]]
        return codes

    except Exception as e:
        logger.error(f"Failed to list codes: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list codes: {str(e)}")


@app.post("/api/lists", response_model=LoincList, tags=["Lists"])
async def create_list(request: LoincListCreate):
    """
    Create a new LOINC code list/collection.

    Creates an empty list that can be populated with LOINC codes.
    """
    if request.name in loinc_lists:
        raise HTTPException(status_code=400, detail=f"List '{request.name}' already exists")

    new_list = LoincList(
        name=request.name,
        description=request.description,
        codes=[]
    )
    loinc_lists[request.name] = new_list

    logger.info(f"Created list: {request.name}")
    return new_list


@app.get("/api/lists", response_model=List[LoincList], tags=["Lists"])
async def get_lists():
    """
    Get all LOINC code lists.

    Returns all created LOINC code lists/collections.
    """
    return list(loinc_lists.values())


@app.get("/api/lists/{list_name}", response_model=LoincList, tags=["Lists"])
async def get_list(list_name: str):
    """
    Get a specific LOINC code list.

    Retrieves a LOINC code list by name.
    """
    if list_name not in loinc_lists:
        raise HTTPException(status_code=404, detail=f"List '{list_name}' not found")

    return loinc_lists[list_name]


@app.post("/api/lists/{list_name}/codes", response_model=LoincList, tags=["Lists"])
async def add_codes_to_list(list_name: str, request: AddToListRequest):
    """
    Add LOINC codes to a list.

    Adds one or more LOINC codes to an existing list.
    """
    if list_name not in loinc_lists:
        raise HTTPException(status_code=404, detail=f"List '{list_name}' not found")

    # Verify codes exist
    for code in request.codes:
        results = qdrant_client.scroll(
            collection_name=config.QDRANT_COLLECTION_NAME,
            scroll_filter=Filter(
                must=[
                    FieldCondition(
                        key="LOINC code",
                        match=MatchValue(value=code)
                    )
                ]
            ),
            limit=1
        )
        if not results[0]:
            raise HTTPException(status_code=404, detail=f"LOINC code '{code}' not found")

    # Add codes to list (avoid duplicates)
    current_list = loinc_lists[list_name]
    for code in request.codes:
        if code not in current_list.codes:
            current_list.codes.append(code)

    logger.info(f"Added {len(request.codes)} codes to list '{list_name}'")
    return current_list


@app.delete("/api/lists/{list_name}", tags=["Lists"])
async def delete_list(list_name: str):
    """
    Delete a LOINC code list.

    Removes a list by name.
    """
    if list_name not in loinc_lists:
        raise HTTPException(status_code=404, detail=f"List '{list_name}' not found")

    del loinc_lists[list_name]
    logger.info(f"Deleted list: {list_name}")
    return {"message": f"List '{list_name}' deleted successfully"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=config.LOG_LEVEL.lower()
    )
