"""Look up SOUTHAMPTON in the SFDC export and check for any existing data in inventory."""
import csv
import os

# Check SFDC export for SOUTHAMPTON
csv_path = os.path.join(
    os.environ['USERPROFILE'],
    'OneDrive - New York e-Health Collaborative',
    'Documents', 'code', 'SQLForS3InventoryOfPDR',
    'PDRHospitalDataVolumneAnalaysisIncludingSparcsForSize',
    '1-Input-Data', 'SFDC-export-RAW-20261106.csv'
)

print("=== SOUTHAMPTON in Salesforce Export ===")
with open(csv_path, newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    for row in reader:
        name = row.get('Organization Name', '').lower()
        code = row.get('Code', '').lower()
        if 'southampton' in name or 'southampton' in code:
            print(f"  Code: {row['Code']}")
            print(f"  Name: {row['Organization Name']}")
            print(f"  QE: {row['QE Name']}")
            print(f"  Type: {row['Organization Type']}")
            print(f"  Code Status: {row['Code Status']}")
            print(f"  Facility ID: {row['NYS-Facility ID']}")
            print()

# Also check the hospital AA reference CSV
aa_path = os.path.join(
    os.environ['USERPROFILE'],
    'OneDrive - New York e-Health Collaborative',
    'Documents', 'code', 'SQLForS3InventoryOfPDR',
    'ListOfAllAAforHospitals.csv'
)

if os.path.exists(aa_path):
    print("=== SOUTHAMPTON in ListOfAllAAforHospitals.csv ===")
    with open(aa_path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            vals = ' '.join(str(v).lower() for v in row.values())
            if 'southampton' in vals:
                print(f"  {dict(row)}")
                print()

# Check the Healthix memo files for SOUTHAMPTON references
memo_dir = os.path.join(
    os.environ['USERPROFILE'],
    'OneDrive - New York e-Health Collaborative',
    'Documents', 'code', 'SQLForS3InventoryOfPDR',
    'HospitalAnalysis', 'MemoPerHospital'
)
print("=== SOUTHAMPTON memo files ===")
for fname in os.listdir(memo_dir):
    if 'southampton' in fname.lower():
        print(f"  Found: {fname}")
