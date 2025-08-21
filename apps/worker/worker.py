import os
import json
import signal
import sys
import tempfile
import logging
from typing import Dict, Any
import boto3
from dotenv import load_dotenv

from db import get_document_by_s3_key, update_document_status
from storage import download_s3_object, get_content_type_from_key
from ocr import process_document

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

load_dotenv()

# Global flag for graceful shutdown
shutdown_flag = False


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global shutdown_flag
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    shutdown_flag = True


def parse_s3_event(message_body: str) -> Dict[str, str]:
    """Parse S3 event from SQS message"""
    try:
        event = json.loads(message_body)
        
        # Handle S3 event notification format
        if 'Records' in event:
            record = event['Records'][0]
            bucket = record['s3']['bucket']['name']
            key = record['s3']['object']['key']
        else:
            # Handle direct message format for testing
            bucket = event.get('bucket')
            key = event.get('key')
            
        return {'bucket': bucket, 'key': key}
    except Exception as e:
        logger.error(f"Failed to parse S3 event: {e}")
        raise


def process_message(message: Dict[str, Any]) -> bool:
    """Process a single SQS message"""
    try:
        # Parse S3 event
        s3_info = parse_s3_event(message['Body'])
        bucket = s3_info['bucket']
        key = s3_info['key']
        
        logger.info(f"Processing S3 object: s3://{bucket}/{key}")
        
        # 1. Find document in database
        document = get_document_by_s3_key(key)
        if not document:
            logger.warning(f"No document found for S3 key: {key}")
            return True  # Delete message as it's not actionable
        
        document_id = document['id']
        
        # 2. Update status to processing
        update_document_status(document_id, "processing")
        logger.info(f"Set document {document_id} status to processing")
        
        # 3. Download file to temp location
        content_type = get_content_type_from_key(key)
        
        with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
            tmp_path = tmp_file.name
            
        try:
            # Debug: Test AWS connectivity
            import boto3
            s3_client = boto3.client(
                's3',
                region_name=os.getenv("AWS_REGION"),
                aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
            )
            logger.info(f"DEBUG: Testing S3 connectivity for bucket: {bucket}, key: {key}")
            logger.info(f"DEBUG: AWS credentials - Access Key: {os.getenv('AWS_ACCESS_KEY_ID')[:10]}..., Region: {os.getenv('AWS_REGION')}")
            
            # Check container time
            import datetime
            logger.info(f"DEBUG: Container time: {datetime.datetime.utcnow()}")
            try:
                response = s3_client.head_object(Bucket=bucket, Key=key)
                logger.info(f"DEBUG: HeadObject successful: {response}")
            except Exception as e:
                logger.error(f"DEBUG: HeadObject failed with error: {e}")
                logger.error(f"DEBUG: This is likely a time synchronization issue between Docker and AWS")
                raise e
            
            download_s3_object(bucket, key, tmp_path)
            logger.info(f"Downloaded {key} to {tmp_path}")
            
            # 4. Process document (OCR)
            extracted_data = process_document(tmp_path, content_type)
            logger.info(f"Extracted data from document {document_id}")
            
            # 5. Update database with results
            update_document_status(
                document_id,
                "processed",
                extracted_json=extracted_data
            )
            logger.info(f"Updated document {document_id} with extracted data")
            
            return True
            
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
                
    except Exception as e:
        logger.error(f"Error processing message: {e}")
        
        # Try to update document status to error
        try:
            if 'document_id' in locals():
                update_document_status(document_id, "error", error=str(e))
        except:
            pass
            
        return False  # Don't delete message, let it retry


def main():
    """Main worker loop"""
    global shutdown_flag
    
    # Setup signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    # Initialize SQS client
    sqs = boto3.client(
        'sqs',
        region_name=os.getenv("AWS_REGION"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
    )
    
    queue_url = os.getenv("SQS_QUEUE_URL")
    logger.info(f"Starting worker, polling queue: {queue_url}")
    
    while not shutdown_flag:
        try:
            # Long poll for messages
            response = sqs.receive_message(
                QueueUrl=queue_url,
                MaxNumberOfMessages=1,
                WaitTimeSeconds=20,
                VisibilityTimeout=120
            )
            
            messages = response.get('Messages', [])
            
            for message in messages:
                if shutdown_flag:
                    break
                    
                logger.info(f"Received message: {message['MessageId']}")
                
                # Process message
                success = process_message(message)
                
                if success:
                    # Delete message from queue
                    sqs.delete_message(
                        QueueUrl=queue_url,
                        ReceiptHandle=message['ReceiptHandle']
                    )
                    logger.info(f"Deleted message: {message['MessageId']}")
                else:
                    logger.error(f"Failed to process message: {message['MessageId']}")
                    # Message will become visible again after VisibilityTimeout
                    
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            if not shutdown_flag:
                import time
                time.sleep(5)  # Brief pause before retrying
    
    logger.info("Worker shutdown complete")


if __name__ == "__main__":
    import sys
    
    # Dev mode for local testing
    if len(sys.argv) > 1 and sys.argv[1] == "--dev":
        # Sample S3 event for testing
        sample_event = {
            "Records": [{
                "s3": {
                    "bucket": {"name": "test-bucket"},
                    "object": {"key": "uploads/test-user/sample.pdf"}
                }
            }]
        }
        
        print("Running in dev mode with sample event...")
        message = {"Body": json.dumps(sample_event)}
        success = process_message(message)
        print(f"Processing result: {'Success' if success else 'Failed'}")
    else:
        main()