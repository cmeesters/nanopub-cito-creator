import logging

from nanopub import Nanopub
from rdflib import Graph, URIRef
from rdflib.namespace import RDF

from src.models.citation_types import CITATION_TYPES

logger = logging.getLogger(__name__)

SCHOLARLY = URIRef("http://purl.org/spar/fabio/ScholarlyWork")


def create_nanopub(original_doi, cited_map, conf):
    g = Graph()
    original_uri = URIRef(f"https://doi.org/{original_doi}")
    g.add((original_uri, RDF.type, SCHOLARLY))

    logger.info("Creating nanopub for DOI: %s", original_doi)
    logger.info("Number of citations: %s", len(cited_map))

    for cited_doi, types in cited_map.items():
        cited_uri = URIRef(f"https://doi.org/{cited_doi}")
        logger.info("  Citation: %s with %s type(s): %s", cited_doi, len(types), types)
        for t in types:
            if t not in CITATION_TYPES:
                logger.warning("Unknown citation type: %s", t)
                continue
            pred_uri = URIRef(CITATION_TYPES[t])
            g.add((original_uri, pred_uri, cited_uri))

    # Log the RDF
    rdf_ttl = g.serialize(format="turtle")
    logger.debug("RDF Graph:\n%s", rdf_ttl)

    try:
        np = Nanopub(conf=conf, assertion=g)
        published = np.publish()

        # Log the published nanopub URI
        logger.debug("Published nanopub object: %s", published)

        # Handle different return types from nanopub library
        if isinstance(published, tuple):
            # If it's a tuple, the first element is likely the nanopub object
            published_np = published[0]
            if hasattr(published_np, "uri"):
                uri = published_np.uri
            else:
                # Fallback: try to get URI from source_uri attribute
                uri = getattr(published_np, "source_uri", str(published))
        elif hasattr(published, "uri"):
            uri = published.uri
        else:
            # Fallback for unexpected return type
            uri = str(published)

        logger.info("Published nanopub: %s", uri)
        return uri
    except Exception as e:
        logger.error("Error publishing nanopub: %s", e)
        logger.error("Error type: %s", type(e).__name__)

        # Try to get more details from HTTP error
        if hasattr(e, "response"):
            logger.error("Response status code: %s", e.response.status_code)
            logger.error("Response headers: %s", e.response.headers)
            logger.error("Response text: %s", e.response.text)

        # Log the nanopub that failed
        if "np" in locals():
            try:
                logger.debug(
                    "Failed nanopub RDF:\n%s", np.rdf.serialize(format="turtle")
                )
            except Exception:  # noqa: BLE001
                logger.error("Could not serialize failed nanopub")

        raise
