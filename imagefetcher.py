#!/usr/bin/env python3
"""
Ubuntu Image Fetcher
"I am because we are" - A tool for mindfully collecting images from the web

This script embodies Ubuntu principles:
- Community: Connects to the global web community
- Respect: Handles errors gracefully and respects server resources
- Sharing: Organizes images for later sharing and appreciation
- Practicality: Provides a useful tool for image collection
"""

import requests
import os
import hashlib
import time
from urllib.parse import urlparse, unquote
from pathlib import Path
import mimetypes


class UbuntuImageFetcher:
    """A respectful image fetcher that embodies Ubuntu principles."""
    
    def __init__(self):
        self.base_dir = "Fetched_Images"
        self.downloaded_hashes = set()
        self.session = requests.Session()
        
        # Set a respectful User-Agent
        self.session.headers.update({
            'User-Agent': 'Ubuntu-Image-Fetcher/1.0 (Educational Purpose; Respectful Fetching)'
        })
        
        # Load existing image hashes to prevent duplicates
        self._load_existing_hashes()
    
    def _load_existing_hashes(self):
        """Load hashes of existing images to prevent duplicates."""
        if os.path.exists(self.base_dir):
            for filename in os.listdir(self.base_dir):
                filepath = os.path.join(self.base_dir, filename)
                if os.path.isfile(filepath):
                    try:
                        with open(filepath, 'rb') as f:
                            content = f.read()
                            file_hash = hashlib.md5(content).hexdigest()
                            self.downloaded_hashes.add(file_hash)
                    except Exception:
                        continue  # Skip files we can't read
    
    def _get_file_hash(self, content):
        """Generate MD5 hash of file content for duplicate detection."""
        return hashlib.md5(content).hexdigest()
    
    def _is_safe_content_type(self, content_type):
        """Check if the content type is a safe image format."""
        safe_types = [
            'image/jpeg', 'image/jpg', 'image/png', 'image/gif', 
            'image/webp', 'image/bmp', 'image/tiff', 'image/svg+xml'
        ]
        return any(safe_type in content_type.lower() for safe_type in safe_types)
    
    def _get_appropriate_filename(self, url, content_type, response_headers):
        """Extract or generate an appropriate filename."""
        # Try to get filename from Content-Disposition header
        content_disposition = response_headers.get('content-disposition', '')
        if 'filename=' in content_disposition:
            filename = content_disposition.split('filename=')[1].strip('"\'')
            return unquote(filename)
        
        # Extract from URL
        parsed_url = urlparse(url)
        filename = os.path.basename(parsed_url.path)
        filename = unquote(filename)
        
        # If no filename or no extension, generate one
        if not filename or '.' not in filename:
            # Try to determine extension from content type
            extension = mimetypes.guess_extension(content_type.split(';')[0])
            if not extension:
                extension = '.jpg'  # Default fallback
            
            # Generate filename from URL domain and timestamp
            domain = parsed_url.netloc.replace('.', '_')
            timestamp = int(time.time())
            filename = f"{domain}_{timestamp}{extension}"
        
        return filename
    
    def _ensure_unique_filename(self, filepath):
        """Ensure filename is unique by adding counter if needed."""
        if not os.path.exists(filepath):
            return filepath
        
        base, ext = os.path.splitext(filepath)
        counter = 1
        
        while True:
            new_filepath = f"{base}_{counter}{ext}"
            if not os.path.exists(new_filepath):
                return new_filepath
            counter += 1
    
    def fetch_image(self, url):
        """
        Fetch a single image from URL with comprehensive error handling.
        
        Returns:
            tuple: (success: bool, message: str, filepath: str or None)
        """
        try:
            print(f" Analyzing URL: {url}")
            
            # First, make a HEAD request to check the resource
            head_response = self.session.head(url, timeout=10, allow_redirects=True)
            content_type = head_response.headers.get('content-type', '')
            content_length = head_response.headers.get('content-length')
            
            # Check if it's actually an image
            if not self._is_safe_content_type(content_type):
                return False, f" Not a safe image format: {content_type}", None
            
            # Check file size (limit to 50MB)
            if content_length and int(content_length) > 50 * 1024 * 1024:
                return False, f" File too large: {content_length} bytes", None
            
            print(f"📋 Content-Type: {content_type}")
            if content_length:
                size_mb = int(content_length) / (1024 * 1024)
                print(f" Size: {size_mb:.2f} MB")
            
            # Now fetch the actual image
            print(" Downloading image...")
            response = self.session.get(url, timeout=30, stream=True)
            response.raise_for_status()
            
            # Read content in chunks to handle large files
            content = b''
            downloaded_size = 0
            max_size = 50 * 1024 * 1024  # 50MB limit
            
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    downloaded_size += len(chunk)
                    if downloaded_size > max_size:
                        return False, " File too large during download", None
                    content += chunk
            
            # Check for duplicates
            file_hash = self._get_file_hash(content)
            if file_hash in self.downloaded_hashes:
                return False, " Duplicate image already exists", None
            
            # Create directory
            os.makedirs(self.base_dir, exist_ok=True)
            
            # Determine filename
            filename = self._get_appropriate_filename(url, content_type, response.headers)
            filepath = os.path.join(self.base_dir, filename)
            filepath = self._ensure_unique_filename(filepath)
            
            # Save the image
            with open(filepath, 'wb') as f:
                f.write(content)
            
            # Add hash to our set
            self.downloaded_hashes.add(file_hash)
            
            return True, f" Successfully fetched: {os.path.basename(filepath)}", filepath
            
        except requests.exceptions.Timeout:
            return False, " Request timeout - server took too long to respond", None
        except requests.exceptions.ConnectionError:
            return False, " Connection error - could not reach the server", None
        except requests.exceptions.HTTPError as e:
            return False, f" HTTP error {e.response.status_code}: {e}", None
        except requests.exceptions.RequestException as e:
            return False, f" Request error: {e}", None
        except OSError as e:
            return False, f" File system error: {e}", None
        except Exception as e:
            return False, f" Unexpected error: {e}", None
    
    def fetch_multiple_images(self, urls):
        """Fetch multiple images with progress tracking."""
        print(f"\n Starting batch download of {len(urls)} images...")
        print("=" * 50)
        
        results = []
        successful = 0
        
        for i, url in enumerate(urls, 1):
            print(f"\n[{i}/{len(urls)}] Processing: {url}")
            success, message, filepath = self.fetch_image(url)
            
            results.append({
                'url': url,
                'success': success,
                'message': message,
                'filepath': filepath
            })
            
            if success:
                successful += 1
                print(f" Saved to: {filepath}")
            else:
                print(f" Failed: {message}")
            
            # Be respectful - small delay between requests
            if i < len(urls):
                time.sleep(0.5)
        
        print("\n" + "=" * 50)
        print(f" Batch complete: {successful}/{len(urls)} images successfully downloaded")
        return results


def main():
    """Main function implementing the Ubuntu Image Fetcher interface."""
    print(" Welcome to the Ubuntu Image Fetcher")
    print(" A tool for mindfully collecting images from the web")
    print(" 'I am because we are' - Ubuntu Philosophy")
    print("=" * 60)
    
    fetcher = UbuntuImageFetcher()
    
    while True:
        print("\nOptions:")
        print("1. Fetch a single image")
        print("2. Fetch multiple images")
        print("3. Exit")
        
        choice = input("\nSelect an option (1-3): ").strip()
        
        if choice == '1':
            url = input("\n Please enter the image URL: ").strip()
            if not url:
                print(" No URL provided.")
                continue
            
            success, message, filepath = fetcher.fetch_image(url)
            print(f"\n{message}")
            
            if success:
                print(f" Image saved to: {filepath}")
                print("\n Connection strengthened. Community enriched.")
            
        elif choice == '2':
            print("\n📋 Enter image URLs (one per line, empty line to finish):")
            urls = []
            while True:
                url = input().strip()
                if not url:
                    break
                urls.append(url)
            
            if not urls:
                print(" No URLs provided.")
                continue
            
            results = fetcher.fetch_multiple_images(urls)
            
            # Summary
            successful_count = sum(1 for r in results if r['success'])
            print(f"\n Final Summary:")
            print(f"    Successful: {successful_count}")
            print(f"    Failed: {len(results) - successful_count}")
            
            if successful_count > 0:
                print(f"\n Connections strengthened. Community enriched.")
        
        elif choice == '3':
            print("\n Thank you for using Ubuntu Image Fetcher!")
            print(" May your digital journey be filled with beautiful discoveries!")
            break
        
        else:
            print(" Invalid choice. Please select 1, 2, or 3.")


if __name__ == "__main__":
    main()
