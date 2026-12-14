
# ---------------------------------------------------------
# 1. IMPORT REQUIRED LIBRARIES
# ---------------------------------------------------------

# os is used to access environment variables from the system.
import os

# load_dotenv loads environment variables from the .env file.
from dotenv import load_dotenv

# create_engine creates the connection between Python and MySQL.
# sessionmaker creates database sessions for performing operations.
# declarative_base is used to define SQLAlchemy ORM models.
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base


# ---------------------------------------------------------
# 2. LOAD ENVIRONMENT VARIABLES
# ---------------------------------------------------------

# Load configuration values stored in the .env file.
# This helps keep database credentials separate from the source code.
load_dotenv()


# ---------------------------------------------------------
# 3. DATABASE CONNECTION URL
# ---------------------------------------------------------

# Construct the MySQL database connection URL using environment variables.
#
# DB_USER     - MySQL username
# DB_PASSWORD - MySQL password
# DB_HOST     - Database server address (e.g., localhost)
# DB_PORT     - MySQL port (usually 3306)
# DB_NAME     - Name of the database
#
# pymysql is the MySQL database driver used by SQLAlchemy.

DATABASE_URL = (
    f"mysql+pymysql://{os.getenv('DB_USER')}:"
    f"{os.getenv('DB_PASSWORD')}@"
    f"{os.getenv('DB_HOST')}:"
    f"{os.getenv('DB_PORT')}/"
    f"{os.getenv('DB_NAME')}"
)


# ---------------------------------------------------------
# 4. CREATE DATABASE ENGINE
# ---------------------------------------------------------

# Create the SQLAlchemy database engine.
# The engine manages database connections between the application and MySQL.
#
# pool_pre_ping=True checks whether a database connection is active
# before using it. This helps prevent errors caused by stale connections.

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)


# ---------------------------------------------------------
# 5. CREATE DATABASE SESSION FACTORY
# ---------------------------------------------------------

# SessionLocal creates individual database sessions whenever required.
#
# autocommit=False:
# Transactions must be explicitly committed.
#
# autoflush=False:
# Changes are not automatically flushed to the database before queries.
#
# bind=engine:
# Connects the session factory to the database engine.

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# ---------------------------------------------------------
# 6. CREATE DECLARATIVE BASE
# Base is the parent class for SQLAlchemy ORM models.
# Database model classes inherit from Base to map Python classes
# to MySQL database tables.

Base = declarative_base()