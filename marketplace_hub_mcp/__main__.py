"""Local stdio entry point."""
from .core import create_server

create_server().run(transport="stdio")
