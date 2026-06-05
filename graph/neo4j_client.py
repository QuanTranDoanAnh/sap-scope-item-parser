from neo4j import GraphDatabase, Driver

from core.config import config


def get_neo4j_driver() -> Driver:
    if not config.neo4j_uri:
        raise ValueError("NEO4J_URI is missing.")

    if not config.neo4j_username:
        raise ValueError("NEO4J_USERNAME is missing.")

    if not config.neo4j_password:
        raise ValueError("NEO4J_PASSWORD is missing.")

    return GraphDatabase.driver(
        config.neo4j_uri,
        auth=(config.neo4j_username, config.neo4j_password),
    )


def verify_neo4j_connection() -> bool:
    driver = get_neo4j_driver()

    try:
        driver.verify_connectivity()
        return True
    finally:
        driver.close()
