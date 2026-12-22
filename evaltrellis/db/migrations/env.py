from alembic import context

from evaltrellis.db.models import Base
from evaltrellis.db.session import get_engine

with get_engine().connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
