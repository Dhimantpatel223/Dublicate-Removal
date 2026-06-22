import hashlib
import os

def get_file_hash(filepath: str, chunk_size: int = 8192) -> str:
    """
    Calculates the SHA-256 hash of a file.
    Reads the file in chunks to efficiently handle large files without consuming too much RAM.
    """
    hasher = hashlib.sha256()
    try:
        with open(filepath, 'rb') as f:
            while chunk := f.read(chunk_size):
                hasher.update(chunk)
        return hasher.hexdigest()
    except Exception as e:
        # Permission denied or file locked
        print(f"Error hashing {filepath}: {e}")
        return ""

def get_fast_hash(filepath: str, chunk_size: int = 8192) -> str:
    """
    Calculates a fast hash by reading only the first and last chunks of a file.
    Useful for very large files where full hashing might be too slow.
    Not currently used by default, but available for extreme performance mode.
    """
    hasher = hashlib.sha256()
    try:
        size = os.path.getsize(filepath)
        with open(filepath, 'rb') as f:
            # Read first chunk
            hasher.update(f.read(chunk_size))
            
            if size > chunk_size * 2:
                # Seek to the end and read last chunk
                f.seek(-chunk_size, os.SEEK_END)
                hasher.update(f.read(chunk_size))
                
        return hasher.hexdigest()
    except Exception as e:
        print(f"Error fast-hashing {filepath}: {e}")
        return ""
