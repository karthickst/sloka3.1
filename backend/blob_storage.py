"""Vercel Blob Storage integration for file uploads"""
import os
import vercel_blob
from typing import BinaryIO
import mimetypes


def upload_to_vercel_blob(file_data: BinaryIO, filename: str) -> dict:
    """
    Upload a file to Vercel Blob storage with inline content disposition

    Args:
        file_data: File binary data
        filename: Original filename

    Returns:
        dict with 'url' and 'pathname' keys
    """
    token = os.environ.get('BLOB_READ_WRITE_TOKEN')
    if not token:
        raise ValueError("BLOB_READ_WRITE_TOKEN environment variable not set")

    # Determine content type
    content_type, _ = mimetypes.guess_type(filename)
    if not content_type:
        content_type = 'application/octet-stream'

    # Read file data into bytes
    file_bytes = file_data.read()

    # Upload using vercel_blob package
    # The put method signature is: put(filename, file_bytes, options)
    result = vercel_blob.put(
        filename,
        file_bytes,
        {"addRandomSuffix": "true"}
    )

    return {
        'url': result.get('url'),
        'pathname': result.get('pathname'),
        'content_type': content_type
    }


def delete_from_vercel_blob(blob_url: str) -> bool:
    """
    Delete a file from Vercel Blob storage

    Args:
        blob_url: The URL of the blob to delete

    Returns:
        True if deletion was successful
    """
    token = os.environ.get('BLOB_READ_WRITE_TOKEN')
    if not token:
        raise ValueError("BLOB_READ_WRITE_TOKEN environment variable not set")

    try:
        # Use vercel_blob package to delete the blob
        vercel_blob.delete(blob_url)
        return True
    except Exception as e:
        print(f"Error deleting blob: {str(e)}")
        return False
