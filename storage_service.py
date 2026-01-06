import os
import boto3
from botocore.client import Config
try:
    from vault_service import VaultService
except ImportError:
    VaultService = None

class StorageService:
    @classmethod
    def get_client(cls):
        storage_provider = os.getenv('STORAGE_PROVIDER', 's3')
        
        if storage_provider == 'minio':
            return cls.get_minio_client()
        return cls.get_s3_client()

    @classmethod
    def get_s3_client(cls):
        # Fallback sequence: Environment -> Vault
        access_key = os.getenv('AWS_ACCESS_KEY_ID')
        secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        region = os.getenv('AWS_REGION', 'us-east-1')

        if not access_key and VaultService:
            secrets = VaultService.get_token('aws')
            if secrets and 'data' in secrets:
                access_key = secrets['data'].get('access_key_id')
                secret_key = secrets['data'].get('secret_access_key')
                region = secrets['data'].get('region', region)

        return boto3.client(
            's3',
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region
        )

    @classmethod
    def get_minio_client(cls):
        access_key = os.getenv('AWS_ACCESS_KEY_ID', 'minioadmin')
        secret_key = os.getenv('AWS_SECRET_ACCESS_KEY', 'minioadmin')
        endpoint = os.getenv('AWS_S3_ENDPOINT', 'http://minio:9000')
        region = os.getenv('AWS_REGION', 'us-east-1')

        return boto3.client(
            's3',
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            config=Config(signature_version='s3v4')
        )

    @classmethod
    def upload_file(cls, file_path, key, bucket=None, is_public=False):
        storage_provider = os.getenv('STORAGE_PROVIDER', 's3')
        
        if not bucket:
            bucket = os.getenv('AWS_BUCKET_NAME')
            if not bucket and VaultService:
                secrets = VaultService.get_token('aws')
                if secrets and 'data' in secrets:
                    bucket = secrets['data'].get('bucket_name')
        
        if not bucket:
            bucket = 'cdn.mundisync.com'

        client = cls.get_client()
        
        extra_args = {}
        if is_public and storage_provider != 'minio':
            extra_args['ACL'] = 'public-read'
        
        client.upload_file(file_path, bucket, key, ExtraArgs=extra_args)
        
        if storage_provider == 'minio':
            public_url = os.getenv('AWS_S3_PUBLIC_URL', 'https://cdn.mundisync.com')
            # Ensure no trailing slash
            public_url = public_url.rstrip('/')
            return f"{public_url}/{bucket}/{key}"
        
        return f"https://cdn.mundisync.com/{key}"

    @classmethod
    def get_presigned_url(cls, key, bucket=None, expires_in=3600):
        if not bucket:
            bucket = os.getenv('AWS_BUCKET_NAME')
            if not bucket and VaultService:
                secrets = VaultService.get_token('aws')
                if secrets and 'data' in secrets:
                    bucket = secrets['data'].get('bucket_name')
        
        if not bucket:
            bucket = 'cdn.mundisync.com'

        client = cls.get_client()
        return client.generate_presigned_url(
            'get_object',
            Params={'Bucket': bucket, 'Key': key},
            ExpiresIn=expires_in
        )
