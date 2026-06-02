import os
import uuid
from datetime import datetime, timezone
from pynamodb.models import Model
from pynamodb.attributes import UnicodeAttribute, UTCDateTimeAttribute
from pynamodb.indexes import GlobalSecondaryIndex, AllProjection


class EmailIndex(GlobalSecondaryIndex):
    """
    This class represents a global secondary index on the email attribute.
    It allows querying users by email since the primary key is 'id'.
    """
    class Meta:
        # index_name should be unique per table
        index_name = "email-index"
        projection = AllProjection()

    email = UnicodeAttribute(hash_key=True)


class User(Model):
    """
    A DynamoDB User model.
    """
    class Meta:
        table_name = os.getenv("DYNAMODB_TABLE_NAME", "gap-analyzer-users")
        region = os.getenv("DYNAMODB_REGION", "ap-south-1")
        billing_mode = "PAY_PER_REQUEST"

    id = UnicodeAttribute(hash_key=True, default=lambda: str(uuid.uuid4()))
    email = UnicodeAttribute()
    password_hash = UnicodeAttribute()
    role = UnicodeAttribute(default="client")
    created_at = UTCDateTimeAttribute(default=lambda: datetime.now(timezone.utc))
    updated_at = UTCDateTimeAttribute(default=lambda: datetime.now(timezone.utc))

    email_index = EmailIndex()
