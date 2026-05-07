from dotenv import load_dotenv
load_dotenv()  

from app import create_app, db
from app.ingest.off import ingest_brand_from_off
from app.ingest.fdc import ingest_from_fdc

app = create_app()

with app.app_context():
    count_off = ingest_brand_from_off("Danone", limit=10)
    count_fdc = ingest_from_fdc("yogurt", limit=10)
    print(f"Imported {count_off} from OFF, {count_fdc} from FDC")
