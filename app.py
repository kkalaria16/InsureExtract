from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
import os
from datetime import datetime, UTC
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import openai
import uuid
import json
import logging
from threading import Thread
import PyPDF2
from concurrent.futures import ThreadPoolExecutor, as_completed
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import pytz
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(threadName)s - %(module)s.%(funcName)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('app.log', mode='a')
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'a-very-secure-default-secret-key')
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
DATABASE_PATH = os.path.join(INSTANCE_DIR, 'database.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DATABASE_PATH}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'Uploads')
app.config['ALLOWED_EXTENSIONS'] = {'pdf'}

db = SQLAlchemy(app)
load_dotenv()
openai.api_key = os.getenv('OPENAI_API_KEY')
client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

if os.getenv('HTTP_PROXY'):
    logger.warning(f"Unsetting HTTP_PROXY: {os.getenv('HTTP_PROXY')}")
    os.environ.pop('HTTP_PROXY', None)
if os.getenv('HTTPS_PROXY'):
    logger.warning(f"Unsetting HTTPS_PROXY: {os.getenv('HTTPS_PROXY')}")
    os.environ.pop('HTTPS_PROXY', None)

if not openai.api_key:
    logger.critical("OpenAI API key is MISSING. Please set OPENAI_API_KEY in .env file.")

# --- Database Models ---
class FieldSet(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), nullable=False, unique=True)
    fields = db.Column(db.JSON, nullable=False)

class BatchJob(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), nullable=True)
    field_set_id = db.Column(db.String(36), db.ForeignKey('field_set.id'), nullable=True)
    fields = db.Column(db.JSON, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='Pending')
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(UTC))
    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)

class Document(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    batch_id = db.Column(db.String(36), db.ForeignKey('batch_job.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='Pending')

class ExtractedData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.String(36), db.ForeignKey('document.id'), nullable=False, unique=True)
    data = db.Column(db.JSON, nullable=False)

# --- Helper Functions ---
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# def extract_text_from_pdf(file_path):
#     logger.info(f"Attempting to extract text from PDF: {file_path}")
#     try:
#         with open(file_path, 'rb') as file:
#             pdf_reader = PyPDF2.PdfReader(file)
#             if pdf_reader.is_encrypted:
#                 try:
#                     pdf_reader.decrypt('')
#                 except Exception as decrypt_err:
#                     logger.warning(f"PDF {file_path} is encrypted, failed to decrypt (err: {decrypt_err}). Text extraction might be limited.")
            
#             text_parts = []
#             for i, page in enumerate(pdf_reader.pages):
#                 try:
#                     page_text = page.extract_text()
#                     if page_text:
#                         text_parts.append(page_text)
#                 except Exception as page_extract_err:
#                     logger.warning(f"Could not extract text from page {i+1} of {file_path}: {page_extract_err}")
            
#             text = "".join(text_parts)
#         logger.info(f"Extracted {len(text)} characters from {file_path}")
#         return text.strip()
#     except Exception as e:
#         logger.error(f"Error extracting text from PDF {file_path}: {e}", exc_info=True)
#         return ""

def clean_response(content):
    """Remove markdown code blocks and extra whitespace from response."""
    if not content:
        return content
    content = re.sub(r'^```(?:json)?\n|\n```$', '', content, flags=re.MULTILINE)
    return content.strip()

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((openai.RateLimitError, openai.APIError, openai.APIConnectionError)),
    after=lambda retry_state: logger.warning(f"Retrying OpenAI API call (attempt {retry_state.attempt_number}) due to: {retry_state.outcome.exception()}")
)
def extract_data_with_openai(file_path, fields):
    """Extract data from a PDF file using OpenAI's file attachment API."""
    try:
        # Upload the PDF file
        with open(file_path, 'rb') as f:
            file = client.files.create(
                file=f,
                purpose="user_data"
            )
        
        try:
            # Prepare the fields prompt
            fields_prompt = "Extract the following fields from the provided document. Return a JSON object with field names as keys and extracted values as values. If a field cannot be found, return an empty string for that field. Ensure the output is valid JSON.\n\nFields:\n"
            for field in fields:
                fields_prompt += f"- {field['name']}: {field.get('description', 'No description provided')}\n"
            
            # Query the model with the PDF and prompt
            response = client.responses.create(
                model="gpt-4.1",
                input=[
                    {"role": "user", "content": [
                        {"type": "input_file", "file_id": file.id},
                        {"type": "input_text", "text": fields_prompt}
                    ]}
                ]
            )
            
            # Extract the response text
            if not response.output or not response.output[0].content:
                logger.error("Empty response from OpenAI API")
                return {}
                
            content = response.output[0].content[0].text
            content = clean_response(content)
            
            if not content:
                logger.error("OpenAI API returned empty response after cleaning")
                return {}
                
            try:
                result = json.loads(content)
                if not isinstance(result, dict):
                    logger.error(f"OpenAI response is not a JSON object: {content}")
                    return {}
                    
                # Ensure all requested fields are present
                field_names = [field['name'] for field in fields]
                extracted = {k: str(v).strip() if v is not None else "" for k, v in result.items()}
                for field in field_names:
                    if field not in extracted:
                        extracted[field] = ""
                        
                logger.info(f"Extracted data: {extracted}")
                return extracted
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse OpenAI response as JSON: {e}. Raw response: {content}")
                return {}
                
        finally:
            # Clean up the uploaded file
            try:
                client.files.delete(file.id)
            except Exception as e:
                logger.warning(f"Error cleaning up OpenAI file {file.id}: {e}")
                
    except Exception as e:
        logger.error(f"OpenAI API error: {e}", exc_info=True)
        raise

def process_document(batch_id, doc_id, filename, fields):
    with app.app_context():
        logger.info(f"Processing document {doc_id} ({filename}) for batch {batch_id}")
        try:
            doc = db.session.get(Document, doc_id)
            if not doc:
                logger.error(f"Document {doc_id} not found for batch {batch_id}")
                return
            
            doc.status = 'Processing'
            db.session.commit()
            logger.info(f"Document {doc_id} status set to Processing")

            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            
            try:
                extracted = extract_data_with_openai(file_path, fields)
                if not extracted:
                    raise ValueError("No data extracted from document")
            except Exception as e:
                logger.error(f"Error processing document {doc_id}: {e}", exc_info=True)
                doc.status = 'Failed'
                extracted_data = ExtractedData(document_id=doc_id, data={})
                db.session.add(extracted_data)
                db.session.commit()
                logger.info(f"Document {doc_id} status set to Failed (extraction error)")
                return
            
            # Check if ExtractedData already exists
            existing_data = db.session.query(ExtractedData).filter_by(document_id=doc_id).first()
            if existing_data:
                existing_data.data = extracted
            else:
                extracted_data = ExtractedData(document_id=doc_id, data=extracted)
                db.session.add(extracted_data)
            
            doc.status = 'Processed' if extracted else 'Failed'
            db.session.commit()
            logger.info(f"Document {doc_id} status set to {doc.status}")
        except Exception as e:
            logger.error(f"Error processing document {doc_id} ({filename}): {e}", exc_info=True)
            if 'doc' in locals():
                doc.status = 'Failed'
                db.session.commit()
                logger.info(f"Document {doc_id} status set to Failed (error)")

def process_batch_job(batch_id):
    with app.app_context():
        logger.info(f"Starting batch job {batch_id}")
        try:
            batch = db.session.get(BatchJob, batch_id)
            if not batch:
                logger.error(f"Batch {batch_id} not found")
                return
            
            batch.start_time = datetime.now(UTC)
            batch.status = 'Processing'
            db.session.commit()

            documents = db.session.query(Document).filter_by(batch_id=batch_id).all()
            if not documents:
                logger.warning(f"No documents found for batch {batch_id}")
                batch.status = 'Failed'
                batch.end_time = datetime.now(UTC)
                db.session.commit()
                return

            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = [
                    executor.submit(process_document, batch_id, doc.id, doc.filename, batch.fields)
                    for doc in documents
                ]
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        logger.error(f"Error in thread for batch {batch_id}: {e}", exc_info=True)

            # Refresh the session and re-query documents to ensure we have the latest statuses
            db.session.expire_all()
            all_docs = db.session.query(Document).filter_by(batch_id=batch_id).all()
            doc_statuses = {doc.filename: doc.status for doc in all_docs}
            logger.info(f"Batch {batch_id} document statuses after processing: {doc_statuses}")

            # Set batch status based on document outcomes
            if any(doc.status == 'Processed' for doc in all_docs):
                batch.status = 'Processed'
            else:
                batch.status = 'Failed'
            batch.end_time = datetime.now(UTC)
            db.session.commit()
            logger.info(f"Batch job {batch_id} completed with status: {batch.status}")
        except Exception as e:
            logger.error(f"Error processing batch {batch_id}: {e}", exc_info=True)
            batch.status = 'Failed'
            batch.end_time = datetime.now(UTC)
            db.session.commit()

# --- Routes ---
@app.route('/')
def index():
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    batch_jobs_data = []
    try:
        jobs = BatchJob.query.order_by(BatchJob.created_at.desc()).limit(50).all()
        for job in jobs:
            field_set_name = 'Custom'
            if job.field_set_id:
                field_set = db.session.get(FieldSet, job.field_set_id)
                if field_set:
                    field_set_name = field_set.name
            
            doc_count = Document.query.filter_by(batch_id=job.id).count()
            batch_jobs_data.append({
                'id': job.id,
                'name': job.name or f"Job {job.id[:8]}",
                'created_at': job.created_at,
                'status': job.status,
                'field_set_name': field_set_name,
                'doc_count': doc_count
            })
    except Exception as e:
        logger.error(f"Error fetching dashboard data: {e}", exc_info=True)
        flash("Error loading dashboard data. Please try again later.", "error")
    return render_template('dashboard.html', batch_jobs=batch_jobs_data)

@app.route('/run_job', methods=['GET', 'POST'])
def run_job():
    field_sets = FieldSet.query.all()
    if request.method == 'POST':
        try:
            timezone_str = request.form.get('timezone', 'UTC').strip()
            try:
                tz = pytz.timezone(timezone_str)
                local_time = datetime.now(tz)
            except pytz.exceptions.UnknownTimeZoneError:
                logger.warning(f"Unknown timezone '{timezone_str}', defaulting to UTC for batch name")
                local_time = datetime.now(UTC)
            
            batch_name_input = request.form.get('batch_name', '').strip()
            batch_name = batch_name_input or f"Batch_{local_time.strftime('%Y%m%d_%H%M%S')}"
            
            field_set_id_input = request.form.get('field_set')
            field_set_id = field_set_id_input if field_set_id_input and field_set_id_input != "custom" else None
            
            fields_to_process = []
            fields_text_input = request.form.get('fields', '').strip()
            
            if field_set_id:
                selected_set = db.session.get(FieldSet, field_set_id)
                if not selected_set:
                    return jsonify({'status': 'error', 'message': 'Selected Field Set not found.'}), 400
                fields_to_process = selected_set.fields.copy()  # Use field set as base
            elif not fields_text_input:
                return jsonify({'status': 'error', 'message': 'Please provide custom fields or select a Field Set.'}), 400
            
            # Override or set fields from textarea if provided
            if fields_text_input:
                fields_to_process = []
                fields_lines = fields_text_input.split('\n')
                for line in fields_lines:
                    line = line.strip()
                    if line:
                        if ':' in line:
                            name, desc = line.split(':', 1)
                            fields_to_process.append({'name': name.strip(), 'description': desc.strip()})
                        else:
                            fields_to_process.append({'name': line, 'description': ''})
            
            if not fields_to_process:
                return jsonify({'status': 'error', 'message': 'At least one field is required.'}), 400
            
            files = request.files.getlist('files')
            if not files or all(not f.filename for f in files):
                return jsonify({'status': 'error', 'message': 'Please upload at least one PDF file.'}), 400
            
            batch_job = BatchJob(
                name=batch_name,
                field_set_id=field_set_id,
                fields=fields_to_process,
                status='Pending'
            )
            db.session.add(batch_job)
            db.session.flush()
            batch_id = batch_job.id

            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            doc_filenames = set()
            doc_count = 0
            for file_storage in files:
                if file_storage and allowed_file(file_storage.filename):
                    filename = secure_filename(file_storage.filename)
                    if filename in doc_filenames:
                        logger.warning(f"Duplicate file {filename} ignored in batch {batch_id}")
                        continue
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file_storage.save(file_path)
                    doc_filenames.add(filename)
                    document = Document(batch_id=batch_id, filename=filename, status='Pending')
                    db.session.add(document)
                    doc_count += 1

            if doc_count == 0:
                db.session.delete(batch_job)
                db.session.commit()
                return jsonify({'status': 'error', 'message': 'No valid PDF files were uploaded.'}), 400

            db.session.commit()

            Thread(target=process_batch_job, args=(batch_id,)).start()

            return jsonify({'status': 'success', 'batch_id': batch_id})
        except Exception as e:
            logger.error(f"Error in run_job POST: {e}", exc_info=True)
            db.session.rollback()
            return jsonify({'status': 'error', 'message': 'An unexpected error occurred while starting the batch job.'}), 500
    return render_template('run_job.html', field_sets=field_sets)

@app.route('/batch_results/<batch_id>')
def batch_results(batch_id):
    try:
        batch_job = db.session.get(BatchJob, batch_id)
        if not batch_job:
            logger.error(f"Batch job {batch_id} not found")
            flash("Batch job not found.", "error")
            return redirect(url_for('dashboard'))

        extracted_data = []
        documents = db.session.query(Document).filter_by(batch_id=batch_id).all()
        logger.info(f"Found {len(documents)} documents for batch {batch_id}")
        for doc in documents:
            data_entry = db.session.query(ExtractedData).filter_by(document_id=doc.id).first()
            if data_entry:
                row = {'document': doc.filename}
                row.update(data_entry.data)
                extracted_data.append(row)
            else:
                logger.warning(f"No ExtractedData for document {doc.id} ({doc.filename})")
        logger.info(f"Extracted data for batch {batch_id}: {extracted_data}")
        return render_template('batch_results.html', batch_job=batch_job, extracted_data=extracted_data)
    except Exception as e:
        logger.error(f"Error loading batch results for {batch_id}: {e}", exc_info=True)
        flash("Error loading batch results.", "error")
        return redirect(url_for('dashboard'))

@app.route('/batch_status/<batch_id>')
def batch_status(batch_id):
    try:
        batch = db.session.get(BatchJob, batch_id)
        if batch:
            return jsonify({'status': batch.status})
        return jsonify({'error': 'Batch job not found'}), 404
    except Exception as e:
        logger.error(f"Error checking status for batch {batch_id}: {e}", exc_info=True)
        return jsonify({'error': 'Internal server error occurred'}), 500

@app.route('/batch/<batch_id>/save_data', methods=['POST'])
def save_batch_data(batch_id):
    try:
        batch_data = request.json.get('data')
        if not batch_data or not isinstance(batch_data, list):
            return jsonify({'status': 'error', 'message': 'Invalid data format.'}), 400

        batch_job = db.session.get(BatchJob, batch_id)
        if not batch_job:
            return jsonify({'status': 'error', 'message': 'Batch job not found.'}), 400

        for row in batch_data:
            filename = row.get('document')
            if not filename:
                continue
            document = db.session.query(Document).filter_by(batch_id=batch_id, filename=filename).first()
            if document:
                data_entry = db.session.query(ExtractedData).filter_by(document_id=document.id).first()
                if data_entry:
                    extracted = {k: str(v).strip() for k, v in row.items() if k != 'document'}
                    data_entry.data = extracted
                    db.session.commit()

        db.session.commit()
        return jsonify({'status': 'success'})
    except Exception as e:
        logger.error(f"Error saving data for batch {batch_id}: {e}", exc_info=True)
        db.session.rollback()
        return jsonify({'status': 'error', 'message': 'Failed to save data.'}), 500

@app.route('/field_sets')
def field_sets():
    try:
        field_sets = FieldSet.query.all()
        running_jobs = BatchJob.query.filter(BatchJob.status.in_(['Pending', 'Processing'])).count()
        return render_template('field_sets.html', field_sets=field_sets, running_jobs=running_jobs)
    except Exception as e:
        logger.error(f"Error loading field sets: {e}", exc_info=True)
        flash("Error loading field sets.", "error")
        return redirect(url_for('dashboard'))

@app.route('/new_field_set', methods=['GET', 'POST'])
def new_field_set():
    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            fields_text = request.form.get('fields', '').strip()
            
            existing_set = FieldSet.query.filter_by(name=name).first()
            if existing_set:
                flash(f"Field Set name '{name}' already exists.", "error")
                return redirect(url_for('new_field_set'))

            fields = []
            for line in fields_text.splitlines():
                line = line.strip()
                if line:
                    if ':' in line:
                        fname, desc = line.split(':', 1)
                        fields.append({'name': fname.strip(), 'description': desc.strip()})
                    else:
                        fields.append({'name': line, 'description': ''})
            if not fields:
                flash("At least one field is required.", "error")
                return redirect(url_for('new_field_set'))

            field_set = FieldSet(name=name, fields=fields)
            db.session.add(field_set)
            db.session.commit()
            flash(f"Field Set '{name}' created successfully.", "success")
            return redirect(url_for('field_sets'))
        except Exception as e:
            logger.error(f"Error creating new field set: {e}", exc_info=True)
            flash("Error creating field set.", "error")
            return redirect(url_for('new_field_set'))
    return render_template('new_field_set.html')

@app.route('/edit_field_set/<field_set_id>', methods=['GET', 'POST'])
def edit_field_set(field_set_id):
    try:
        field_set = db.session.get(FieldSet, field_set_id)
        if not field_set:
            flash("Field set not found.", "error")
            return redirect(url_for('field_sets'))

        running_jobs = BatchJob.query.filter(BatchJob.status.in_(['Pending', 'Processing'])).count()
        if request.method == 'POST' and running_jobs == 0:
            try:
                name = request.form.get('name', '').strip()
                fields_text = request.form.get('fields', '').strip()
                
                existing_set = FieldSet.query.filter(FieldSet.name == name, FieldSet.name != field_set.name).first()
                if existing_set:
                    flash(f"Field Set name '{name}' already exists.", "error")
                    return redirect(url_for('edit_field_set', field_set_id=field_set_id))

                fields = []
                for line in fields_text.splitlines():
                    line = line.strip()
                    if line:
                        if ':' in line:
                            fname, desc = line.split(':', 1)
                            fields.append({'name': fname.strip(), 'description': desc.strip()})
                        else:
                            fields.append({'name': line, 'description': ''})
                if not fields:
                    flash("Fields cannot be empty.", "error")
                    return redirect(url_for('edit_field_set', field_set_id=field_set_id))

                field_set.name = name
                field_set.fields = fields
                db.session.commit()
                flash(f"Field Set '{name}' updated successfully.", "success")
                return redirect(url_for('field_sets'))
            except Exception as e:
                logger.error(f"Error updating field set {field_set_id}: {e}", exc_info=True)
                flash("Error updating field set.", "error")
                return redirect(url_for('edit_field_set', field_set_id=field_set_id))
        
        fields_text = '\n'.join([f"{field['name']}: {field['description']}" for field in field_set.fields if field])
        return render_template('edit_field_set.html', field_set=field_set, fields_text=fields_text, running_jobs=running_jobs)
    except Exception as e:
        logger.error(f"Error loading edit field set {field_set_id}: {e}", exc_info=True)
        flash("Error loading field set.", "error")
        return redirect(url_for('field_sets'))

@app.route('/field_sets/<field_set_id>/fields')
def get_field_set_fields(field_set_id):
    try:
        field_set = db.session.get(FieldSet, field_set_id)
        if not field_set:
            return jsonify({'error': 'Field Set not found.'}), 404
        fields_text = '\n'.join([f"{field['name']}: {field.get('description', '')}" for field in field_set.fields])
        return fields_text, 200, {'Content-Type': 'text/plain'}
    except Exception as e:
        logger.error(f"Error fetching fields for {field_set_id}: {e}", exc_info=True)
        return jsonify({'error': 'Error retrieving fields.'}), 500

@app.route('/Uploads/<filename>')
def uploaded_file(filename):
    try:
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    except Exception as e:
        logger.error(f"Error serving file {filename}: {e}", exc_info=True)
        return jsonify({'error': 'File not found.'}), 404

@app.route('/delete_job/<batch_id>', methods=['POST'])
def delete_job(batch_id):
    """Delete a batch job and its associated documents and extracted data."""
    logger.info(f"Attempting to delete batch job {batch_id}")
    try:
        # Get the job or return 404 if not found
        job = BatchJob.query.get_or_404(batch_id)
        
        # Allow deletion of any job regardless of status
        # Log a warning if the job was in processing state
        if job.status in ['Pending', 'Processing']:
            logger.warning(f'Force deleting job {batch_id} that was in {job.status} state')

        # Delete associated extracted data and document records
        documents = Document.query.filter_by(batch_id=batch_id).all()
        for doc in documents:
            # Delete extracted data but keep the original file in uploads
            ExtractedData.query.filter_by(document_id=doc.id).delete()
        
        # Delete document records (files remain in upload folder)
        Document.query.filter_by(batch_id=batch_id).delete()
        BatchJob.query.filter_by(id=batch_id).delete()
        db.session.commit()
        
        logger.info(f"Successfully deleted batch job {batch_id}")
        return jsonify({'status': 'success', 'message': 'Batch job deleted successfully'})
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting batch job {batch_id}: {e}", exc_info=True)
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/delete_field_set/<field_set_id>', methods=['POST'])
def delete_field_set(field_set_id):
    """Delete a field set if it's not being used by any batch jobs."""
    logger.info(f"Attempting to delete field set {field_set_id}")
    try:
        # Check if any jobs are using this field set
        jobs_using_field_set = BatchJob.query.filter_by(field_set_id=field_set_id).count()
        if jobs_using_field_set > 0:
            return jsonify({'success': False, 'error': 'Cannot delete field set that is being used by existing jobs'}), 400
            
        # Check if any jobs are running
        running_jobs = BatchJob.query.filter(BatchJob.status.in_(['Pending', 'Processing'])).count()
        if running_jobs > 0:
            return jsonify({'success': False, 'error': 'Cannot delete field sets while jobs are running'}), 400
            
        # Delete the field set
        field_set = FieldSet.query.get_or_404(field_set_id)
        db.session.delete(field_set)
        db.session.commit()
        
        logger.info(f"Successfully deleted field set {field_set_id}")
        return jsonify({'success': True, 'redirect': url_for('field_sets')})
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting field set {field_set_id}: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    with app.app_context():
        if not os.path.exists(INSTANCE_DIR):
            os.makedirs(INSTANCE_DIR)
        logger.info("Creating database tables...")
        db.create_all()
        # Verify tables
        inspector = db.inspect(db.engine)
        tables = inspector.get_table_names()
        logger.info(f"Tables in database: {tables}")
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True)