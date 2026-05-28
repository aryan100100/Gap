import logging
from database.user.models import User

LOGGER = logging.getLogger(__name__)

def init_db() -> None:
    """
    Ensure the DynamoDB tables exist.
    Called once on FastAPI startup.
    """
    if not User.exists():
        LOGGER.info(f"Creating DynamoDB table '{User.Meta.table_name}' in {User.Meta.region} ...")
        # create_table will wait for table to be ACTIVE by default
        User.create_table(wait=True)
        LOGGER.info(f"Table '{User.Meta.table_name}' created successfully.")
    else:
        LOGGER.info(f"DynamoDB table '{User.Meta.table_name}' already exists.")
