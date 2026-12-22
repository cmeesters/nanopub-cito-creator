import logging
from nanopub import Nanopub
from rdflib import Graph, URIRef, Namespace
from rdflib.namespace import RDF
from models.citation_types import CITATION_TYPES

SCHOLARLY = URIRef("http://purl.org/spar/fabio/ScholarlyWork")

def create_nanopub(original_doi, cited_map, conf):
    g = Graph()
    original_uri = URIRef(f"https://doi.org/{original_doi}")
    g.add((original_uri, RDF.type, SCHOLARLY))
    
    # Log the RDF being created
    logging.info(f"Creating nanopub for DOI: {original_doi}")
    logging.info(f"Number of citations: {len(cited_map)}")
    
    for cited_doi, types in cited_map.items():
        cited_uri = URIRef(f"https://doi.org/{cited_doi}")
        logging.info(f"  Citation: {cited_doi} with {len(types)} type(s): {types}")
        for t in types:
            if t not in CITATION_TYPES:
                logging.warning(f"Unknown citation type: {t}")
                continue
            pred_uri = URIRef(CITATION_TYPES[t])
            g.add((original_uri, pred_uri, cited_uri))
    
    # Log the RDF
    rdf_ttl = g.serialize(format="turtle")
    logging.info(f"RDF Graph:\n{rdf_ttl}")
    
    try:
        np = Nanopub(conf=conf, assertion=g)

        # Add nanopub types to pubinfo
        CITES = URIRef("http://purl.org/spar/cito/cites")
        SCHOLARLY_WORK = URIRef("http://purl.org/spar/fabio/ScholarlyWork")
        NPX = Namespace("http://purl.org/nanopub/x/")
        np_uri = URIRef("http://purl.org/nanopub/temp/np/")
        np.pubinfo.add((np_uri, NPX.hasNanopubType, CITES))
        np.pubinfo.add((np_uri, NPX.hasNanopubType, SCHOLARLY_WORK))
        nanopub_id, uri = np.publish()

        logging.info(f"Published nanopub: nanopub_id={nanopub_id}, uri={uri}")

        # Construct site URL
        if 'nanopub.sns.it' in uri or 'azul' in uri:
            site_url = uri.replace('/nano/', '/view/')
        else:
            site_url = uri

        return nanopub_id, site_url
    except Exception as e:
        logging.error(f"Error publishing nanopub: {e}")
        logging.error(f"Error type: {type(e).__name__}")
        
        # Try to get more details from HTTP error
        if hasattr(e, 'response'):
            logging.error(f"Response status code: {e.response.status_code}")
            logging.error(f"Response headers: {e.response.headers}")
            logging.error(f"Response text: {e.response.text}")
        
        # Log the nanopub that failed
        if 'np' in locals():
            try:
                logging.error(f"Failed nanopub RDF:\n{np.rdf.serialize(format='turtle')}")
            except:
                logging.error("Could not serialize failed nanopub")
        
        raise
