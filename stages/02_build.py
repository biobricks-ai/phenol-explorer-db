import pandas as pd
import glob
import os
import pyarrow as pa
import pyarrow.parquet as pq

input_dir = "download"
output_dir = "brick"
os.makedirs(output_dir, exist_ok=True)

def safe_read_excel(path):
    files = glob.glob(path)
    if not files:
        return None
    try:
        return pd.read_excel(files[0])
    except Exception as e:
        print(f"Error reading {files[0]}: {e}")
        return None

def safe_read_csv(path):
    if not os.path.exists(path):
        return None
    try:
        return pd.read_csv(path)
    except:
        return None

compounds = safe_read_csv(f"{input_dir}/compounds.csv")
structs = safe_read_csv(f"{input_dir}/compounds-structures.csv")
composition = safe_read_excel(f"{input_dir}/*composition*.xlsx")

if composition is not None:
    print("Raw Composition columns:", composition.columns.tolist())
    
    # Normalize map
    # We want standard names: compound_name, food_name, etc.
    # Current likely names: compound, food, food_group...
    
    rename_final = {
        'compound': 'compound_name',
        'food': 'food_name',
        'n': 'sample_count_n',
        'N': 'sample_count_N'
    }
    
    # Rename matching columns
    composition = composition.rename(columns=rename_final)
    
    # Also handle if they are 'Compound', 'Food' (case insensitive check?)
    # But previous log showed lowercase.
    
    # Generic cleanup for others
    new_cols = []
    seen = set()
    for c in composition.columns:
        clean = c.lower().replace(' ', '_').replace('-', '_')
        # specific manual fixes if the rename didn't catch them due to case mismatch
        if clean == 'compound' and 'compound_name' not in composition.columns:
            clean = 'compound_name'
        if clean == 'food' and 'food_name' not in composition.columns:
            clean = 'food_name'
            
        if clean in seen:
            clean = clean + "_dup"
        seen.add(clean)
        new_cols.append(clean)
    
    composition.columns = new_cols
    print("Cleaned Composition columns:", composition.columns.tolist())

    # Merge Compounds
    if compounds is not None:
        compounds = compounds.rename(columns={'id': 'compound_id', 'name': 'compound_name'})
        # Strip strings
        if 'compound_name' in composition.columns:
             composition['compound_name'] = composition['compound_name'].astype(str).str.strip()
             compounds['compound_name'] = compounds['compound_name'].astype(str).str.strip()
             
             composition = composition.merge(compounds[['compound_id', 'compound_name', 'cas_number']], on='compound_name', how='left')

    # Merge Structures
    if structs is not None:
        structs = structs.rename(columns={'id': 'compound_id', 'smiles': 'smiles'})
        if 'compound_id' in composition.columns:
            composition = composition.merge(structs[['compound_id', 'smiles']], on='compound_id', how='left')

    # Ensure SMILES
    if 'smiles' not in composition.columns:
        composition['smiles'] = None

    # Convert object to string
    for col in composition.columns:
        if composition[col].dtype == 'object':
            composition[col] = composition[col].astype(str)

    # Save
    table = pa.Table.from_pandas(composition)
    pq.write_table(table, f"{output_dir}/data.parquet")
    print(f"Written {len(composition)} records to data.parquet")

else:
    print("Composition data missing!")
    exit(1)
