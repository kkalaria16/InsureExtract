# InsureExtract

**InsureExtract** is an intelligent document processing system that leverages Generative AI to automate the extraction of structured data from insurance policy documents. It transforms static PDF files into actionable data, eliminating manual entry and streamlining workflows for insurance brokers, agencies, and claims processors.

![InsureExtract Banner](static/images/banner.png)

---

## Table of Contents

1. [Overview](#overview)
2. [Motivation & Business Value](#motivation--business-value)
3. [Use Cases](#use-cases)
4. [User Stories](#user-stories)
5. [Core Features](#core-features)
6. [Screenshots](#screenshots)
7. [Technology Stack](#technology-stack)
8. [System Requirements](#system-requirements)
9. [Installation & Setup](#installation--setup)
10. [Configuration](#configuration)
11. [Usage Guide](#usage-guide)
12. [Project Architecture](#project-architecture)
13. [API & Database Overview](#api--database-overview)
14. [Processing Pipeline](#processing-pipeline)
15. [Troubleshooting](#troubleshooting)
16. [Future Directions & Roadmap](#future-directions--roadmap)
17. [Contributing](#contributing)
18. [License](#license)

---

## Overview

InsureExtract is a **Flask-based web application** designed to modernize the insurance document handling process. Built on three core pillars:

1.  **Flexible Data Definition** — Users define "Field Sets" to specify exactly what data to extract (e.g., "Policy Number", "Effective Date", "Premium Amount") using natural language.
2.  **AI-Powered Extraction** — The system uses OpenAI's **gpt-4.1** multimodal model. PDFs are sent as file attachments, allowing the model to natively read and understand the document content without traditional OCR or vision-only processing.
3.  **Batch Processing** — Capable of processing hundreds of documents simultaneously in the background, freeing up staff for higher-value tasks.

---

## Motivation & Business Value

### Problem Statement

Insurance professionals spend countless hours manually keying data from policy documents, binders, and claims forms into agency management systems. This process is:
-   **Slow**: Manual entry limits the volume of business an agency can handle.
-   **Error-Prone**: Typos and transpositions can lead to coverage gaps or billing errors.
-   **Costly**: High labor costs are associated with low-value data entry tasks.

### Business Value Proposition

InsureExtract delivers measurable value:

| Benefit | Impact |
|---------|--------|
| **Efficiency** | Reduces processing time from minutes per document to seconds. |
| **Scalability** | Handle spikes in volume (e.g., renewal season) without hiring temp staff. |
| **Accuracy** | AI extraction minimizes human error and standardizes data output. |
| **Flexibility** | Adapt to new carrier forms instantly by creating new Field Sets—no coding required. |

---

## Use Cases

### 1. **Policy Checking & Renewal**
A brokerage receives hundreds of renewal policies from carriers. InsureExtract automatically extracts key coverage limits, premiums, and dates. Staff can then quickly compare these against the previous year's data to identify changes, rather than reading every page manually.

### 2. **Claims Intake**
When a First Notice of Loss (FNOL) is received as a PDF, InsureExtract parses the claimant details, incident description, and policy information, populating the claims management system immediately.

### 3. **Certificate of Insurance (COI) Tracking**
Contractors submit COIs to verify coverage. The system extracts the insured name, policy expiration dates, and liability limits to ensure compliance with project requirements.

---

## User Stories

### Agency Staff / Account Managers
-   **As an** Account Manager, **I want to** upload a batch of 50 renewal policies **so that** I can have the data extracted while I answer client emails.
-   **As a** CSR, **I want to** define a custom field set for "Commercial Auto" **so that** I can capture specific vehicle schedules and driver lists.
-   **As a** user, **I want to** review and edit the extracted data side-by-side with the document **so that** I can verify accuracy before exporting.

### Operations / Admin
-   **As an** Ops Manager, **I want to** see a dashboard of all processing jobs **so that** I can track throughput and identify bottlenecks.
-   **As an** Admin, **I want to** manage API keys and field sets **so that** the team has a consistent and secure configuration.

---

## Core Features

### 1. **Custom Field Sets**
-   **Template-Free Extraction**: Unlike legacy OCR, you don't need to draw zones or train templates. Just list the fields you want.
-   **Natural Language Prompts**: Define fields like "Total Premium (including taxes)" to guide the AI.
-   **Reusable Schemas**: Save field sets for different lines of business (Property, Auto, Workers Comp).

### 2. **Intelligent Batch Processing**
-   **Asynchronous Execution**: Jobs run in the background using Python threads.
-   **Bulk Upload**: Drag-and-drop interface supports uploading dozens of PDFs at once.
-   **Duplicate Detection**: Automatically skips files that have already been processed in the current batch.

### 3. **Interactive Data Review**
-   **Side-by-Side View**: View the PDF and extracted data on the same screen (Planned).
-   **Inline Editing**: Click any extracted value to correct it.
-   **Status Indicators**: Clear visual cues for documents that are Pending, Processing, Processed, or Failed.

### 4. **Robust Error Handling**
-   **Retry Logic**: Automatically retries failed API calls to OpenAI to handle transient network issues.
-   **Graceful Degradation**: If one document fails, the rest of the batch continues processing.
-   **Detailed Logging**: Comprehensive logs for troubleshooting extraction issues.

---

## Screenshots

### Dashboard
![Dashboard](static/images/dashboard.png)
*Real-time view of recent batch jobs and processing status.*

### Run a Batch Job
![Run a Batch Job](static/images/batch_job_run.png)\
*View the status of a running batch job.*

![Inspect/Delete PDF](static/images/batch_job_inspect_delete.png)\
*View a PDF or delete it from the batch.*

### Field Set Configuration
![Field Sets](static/images/field_sets.png)\
*Easy-to-use interface for defining and managing custom extraction fields.*

![Create New Field Set](static/images/create_new_field_set.png)\
*Create a new field set.*

![Edit Field Set](static/images/edit_field_set.png)\
*Edit an existing field set.*

### Batch Results
![Batch Results - Review](static/images/results.png)
*Review and edit extracted data.*

![Batch Results - Pending](static/images/results_pending.png)
*View the status of a running batch job.*

---

## Technology Stack

### Backend
-   ![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white) **Python 3.12**: Core application logic.
-   ![Flask](https://img.shields.io/badge/Flask-2.3+-000000?style=flat-square&logo=flask&logoColor=white) **Flask**: Lightweight WSGI web application framework.
-   ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-D71F00?style=flat-square) **SQLAlchemy**: ORM for database interactions.
-   ![OpenAI](https://img.shields.io/badge/OpenAI-GPT4.1-412991?style=flat-square&logo=openai&logoColor=white) **OpenAI API**: gpt-4.1 multimodal model for document understanding.
-   ![Tenacity](https://img.shields.io/badge/Tenacity-Retry-blue?style=flat-square) **Tenacity**: Robust retry library for API stability.

### Frontend
-   ![HTML5](https://img.shields.io/badge/HTML5-Markup-E34C26?style=flat-square&logo=html5&logoColor=white) **HTML5 / Jinja2**: Server-side rendered templates.
-   ![CSS3](https://img.shields.io/badge/CSS3-Styling-1572B6?style=flat-square&logo=css3&logoColor=white) **CSS3**: Custom styling for a clean, professional UI.
-   ![JavaScript](https://img.shields.io/badge/JavaScript-ES6-F7DF1E?style=flat-square&logo=javascript&logoColor=black) **JavaScript**: Dynamic form handling and AJAX updates.

### Infrastructure
-   ![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=flat-square&logo=sqlite&logoColor=white) **SQLite**: Zero-configuration embedded database.
-   ![uv](https://img.shields.io/badge/uv-Package%20Manager-purple?style=flat-square) **uv**: Extremely fast Python package installer and resolver.

---

## System Requirements

-   **Operating System**: Windows 10/11, macOS, or Linux.
-   **Python**: Version 3.12 or higher.
-   **API Access**: A valid OpenAI API key with access to `gpt-4.1` (or compatible multimodal models).
-   **Network**: Stable internet connection (required for API calls).

---

## Installation & Setup

### Step 1: Clone the Repository
```bash
git clone <repository-url>
cd InsureExtract
```

### Step 2: Set Up Virtual Environment
We recommend using `uv` for fast setup, but standard `pip` works too.

**Option A: Using uv (Recommended)**
```bash
# Install uv if you haven't already
pip install uv

# Create virtual environment
uv venv

# Activate environment
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux

# Install dependencies
uv sync
```

**Option B: Using standard pip**
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Step 3: Configure Environment
Create a `.env` file in the project root:

```env
# Required: Your OpenAI API Key
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Optional: Flask Security Key (Generated automatically if not set)
FLASK_SECRET_KEY=your-super-secret-key
```

### Step 4: Run the Application
```bash
python app.py
```
You will see output indicating the server is running:
```
 * Running on http://127.0.0.1:5000
 * Debugger is active!
```
Open your browser to **http://127.0.0.1:5000**.

---

## Configuration

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | **Yes** | The API key used to authenticate with OpenAI. Must have access to `gpt-4.1`. |
| `FLASK_SECRET_KEY` | No | Used for signing session cookies. Set this for production security. |
| `HTTP_PROXY` | No | If set, the app will attempt to unset it to avoid conflicts with OpenAI's client. |
| `HTTPS_PROXY` | No | Same as above. |

---

## Usage Guide

### 1. Define a Field Set
Before processing documents, tell the system what to look for.
1.  Go to **Field Sets** -> **New Field Set**.
2.  Name it (e.g., "Commercial Property").
3.  Add fields. You can provide a description to help the AI:
    *   `Policy Number`
    *   `Total Premium: The final premium amount on the declarations page`
    *   `Effective Date`
4.  Save the Field Set.

### 2. Run a Batch Job
1.  Click **Run Job**.
2.  Select your new "Commercial Property" field set.
3.  Drag and drop 10-20 PDF files into the upload zone.
4.  Click **Start Processing**.
5.  The system will queue the job and process files in the background.

### 3. Review & Export
1.  Monitor progress on the **Dashboard**.
2.  Click the job name to see results.
3.  Review the extracted data table.
4.  (Future) Click **Export to Excel** to download the dataset.

---

## Project Architecture

### Directory Structure

```
InsureExtract/
├── app.py                  # Main application controller & models
├── app.log                 # Application logs
├── requirements.txt        # Dependency list
├── pyproject.toml          # Project metadata
├── uv.lock                 # Lock file for dependencies
├── .env                    # Secrets (not committed)
├── LICENSE                 # License file
├── instance/
│   └── database.db         # SQLite database
├── static/
│   ├── css/                # Stylesheets
│   ├── js/                 # Frontend scripts
│   └── images/             # Application images
├── templates/              # Jinja2 HTML templates
│   ├── dashboard.html
│   ├── run_job.html
│   └── ...
└── uploads/                # Temp storage for PDF files
```

### Component Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    Web Browser / UI                     │
└─────────────────┬───────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────┐
│              Flask Web Server (app.py)                  │
│  ┌────────────┐  ┌──────────────┐  ┌──────────────────┐ │
│  │  Routing   │  │ Request      │  │ Template         │ │
│  │  & Views   │  │ Handling     │  │ Rendering        │ │
│  └────────────┘  └──────────────┘  └──────────────────┘ │
└────────────────┬────────────────────────────────────────┘
                 │
        ┌────────┼─────────┬─────────────────┐
        │        │         │                 │
┌───────▼──┐ ┌───▼────┐ ┌──▼─────────┐ ┌─────▼──────┐
│  SQLite  │ │ Async  │ │  OpenAI    │ │ File       │
│ Database │ │ Thread │ │ gpt-4.1    │ │ Storage    │
│ (DB Ops) │ │ Pool   │ │ (Attach)   │ │ (Uploads)  │
└──────────┘ └────────┘ └────────────┘ └────────────┘
```

---

## API & Database Overview

### Database Schema (SQLAlchemy)

#### `FieldSet`
Defines the schema for extraction.
-   `id`: UUID
-   `name`: String (Unique)
-   `fields`: JSON (List of field definitions)

#### `BatchJob`
Represents a user-initiated processing task.
-   `id`: UUID
-   `status`: Pending, Processing, Processed, Failed
-   `created_at`: Timestamp
-   `fields`: JSON (Snapshot of fields used for this job)

#### `Document`
A single file within a batch.
-   `id`: UUID
-   `batch_id`: Foreign Key
-   `filename`: String
-   `status`: Pending, Processing, Processed, Failed

#### `ExtractedData`
The results of the AI extraction.
-   `document_id`: Foreign Key
-   `data`: JSON (Key-value pairs of extracted data)

---

## Processing Pipeline

1.  **Upload**: User uploads PDFs. Files are validated (extension check) and saved to `uploads/`.
2.  **Job Creation**: A `BatchJob` record is created, and `Document` records are created for each file.
3.  **Async Processing**: A background thread (`process_batch_job`) picks up the job.
4.  **Concurrency**: A `ThreadPoolExecutor` processes up to 4 documents in parallel.
5.  **AI Extraction**:
    *   The PDF is uploaded to OpenAI's Files API as a user attachment.
    *   A prompt is constructed using the Field Set definitions.
    *   **gpt-4.1** (multimodal) reads the attached file and returns a JSON object.
6.  **Cleanup**: The file is deleted from OpenAI's storage.
7.  **Storage**: The JSON result is saved to the `ExtractedData` table.
8.  **Completion**: Once all documents are processed, the Batch Job status is updated.

---

## Troubleshooting

### Common Issues & Solutions

#### Issue: "OpenAI API Key Invalid"
**Symptoms:** Error message when uploading forms or job fails immediately.
**Solutions:**
1.  Verify `.env` file exists in root directory.
2.  Check API key is correctly copied (no extra spaces).
3.  Verify API key has active credits and access to `gpt-4.1`.

#### Issue: "Database Error" or "No Such Table"
**Symptoms:** Application crashes or can't save data.
**Solutions:**
1.  Delete `instance/database.db`.
2.  Restart the application (`python app.py`) to recreate the DB.
3.  Check `instance/` directory permissions.

#### Issue: Slow Processing
**Symptoms:** Batch jobs take a long time to complete.
**Solutions:**
1.  Processing speed depends on OpenAI API latency and file size.
2.  The system processes 4 files concurrently.
3.  Check your internet connection speed.

---

## Future Directions & Roadmap

### Version 2.0 (Planned)

#### Authentication & Authorization
-   [ ] User login system with email/password.
-   [ ] Role-based access control (Admin vs. User).
-   [ ] Audit logs for all actions.

#### Enhanced Features
-   [ ] **Multi-Format Export**: Export results to PDF, JSON, XML, and Excel.
-   [ ] **Webhooks**: Notify external systems when a batch is complete.
-   [ ] **Email Notifications**: Alert users when jobs finish.

#### Integrations
-   [ ] **Cloud Storage**: Import from Dropbox/Google Drive.

### Version 3.0 (Insurance Domain Focus)

#### Industry Integrations
-   [ ] **AMS Connectivity**: Direct integration with Applied Epic, Vertafore, and AMS360.
-   [ ] **ACORD Forms**: Automatically populate ACORD 125/126 forms from extracted data.
-   [ ] **Carrier APIs**: Direct submission to carrier quoting portals.

#### Advanced Insurance Logic
-   [ ] **Policy Checking**: Automated comparison of renewal vs. expiring policy.
-   [ ] **Coverage Gap Analysis**: AI-driven suggestions for missing coverages.
-   [ ] **Binder Verification**: Ensure binders match the quoted proposal.

---

## Contributing

We welcome contributions! Please follow these guidelines:

1.  **Fork** the repository.
2.  Create a **feature branch**: `git checkout -b feature/your-feature-name`.
3.  Make your changes with clear, descriptive commits.
4.  **Push** to your fork: `git push origin feature/your-feature-name`.
5.  Submit a **Pull Request**.

### Code Standards
-   Follow PEP 8 for Python code.
-   Ensure all new features have error handling.
-   Update `requirements.txt` if adding new dependencies.

---

## License

This project is licensed under the [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) license. This means you may share and adapt the work with attribution, for non‑commercial use, and under the same license.

See LICENSE file for details.
![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-lightgrey.svg)
