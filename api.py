"""
FastAPI application to expose the Pharma Compliance Pipeline via a REST API.
"""

import os
import shutil
import tempfile
import time
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

import config
from models.schemas import PipelineOutput
from pipeline.graph import build_pipeline
from pipeline.state import PipelineState

app = FastAPI(
    title="Pharma Compliance Agentic API",
    description="API for pharmaceutical compliance data extraction and validation",
    version="1.0.0",
)

# Allow CORS for potential frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize pipeline once at startup
pipeline = None

@app.on_event("startup")
async def startup_event():
    global pipeline
    pipeline = build_pipeline()


@app.post("/api/v1/analyze-report")
async def analyze_report(
    file: UploadFile = File(...),
    query: str = Form("Extract all tables containing numerical data related to Product Release Testing or Stability Studies. Validate the extracted values against predefined compliance ranges and provide a statistical summary.")
):
    """
    Ingest a PDF QC report, run it through the multi-agent pipeline, and return the analysis.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    # Create a temporary directory to store the uploaded file
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_file_path = Path(temp_dir) / file.filename
        
        # Save the uploaded file
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Build initial state
        initial_state: PipelineState = {
            "document_path": str(temp_file_path),
            "query": query,
            "errors": [],
        }

        # Run pipeline
        try:
            result = pipeline.invoke(initial_state)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Pipeline execution failed: {str(e)}")

        # Build output model
        output = PipelineOutput(
            document_path=file.filename,
            query=query,
            product_name=result.get("product_name"),
            batch_number=result.get("batch_number"),
            extracted_records=result.get("extracted_records", []),
            validation_report=result.get("validated_records", []),
            analytical_summary=result.get("analytical_summary"),
            errors=result.get("errors", []),
        )

        # Exclude the heavy parameter_statistics details to keep JSON payload clean
        # but keep the aggregate insights
        if output.analytical_summary:
            response_data = output.model_dump(
                exclude={"analytical_summary": {"parameter_statistics": {"__all__": {"values"}}}}
            )
        else:
            response_data = output.model_dump()

        return JSONResponse(content=response_data)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
