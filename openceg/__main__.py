import argparse,json
from .core import check_company
def main():
    p=argparse.ArgumentParser(description="OpenCég – nyílt forrású cégátvilágítás");p.add_argument("name");p.add_argument("tax_id");p.add_argument("--registration-number",default="");p.add_argument("--since");a=p.parse_args()
    try: print(json.dumps(check_company(a.name,a.tax_id,a.registration_number,a.since),ensure_ascii=False,indent=2))
    except ValueError as e:p.error(str(e))
if __name__=="__main__":main()
