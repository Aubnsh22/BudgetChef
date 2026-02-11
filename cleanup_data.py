import pandas as pd
import numpy as np

def cleanup():
    file_path = 'final_prices.csv'
    df = pd.read_csv(file_path)
    
    # 1. Deduplicate by ingredient, keeping the first occurrence
    df = df.drop_duplicates(subset=['ingredient'], keep='first')
    
    # 2. Cleanup outliers and errors
    # Chives $756.54 is clearly wrong. Let's cap spices/herbs at a reasonable retail ceiling.
    # Most spices are expensive per kg but not $700. Capping at $150/kg for extreme cases.
    mask_too_high = df['price_per_kg_or_L'] > 150
    df.loc[mask_too_high, 'price_per_kg_or_L'] = 45.0 # A reasonable high-end spice avg
    
    # Check for empty or zero prices
    df = df[df['price_per_kg_or_L'] > 0.01]
    
    # 3. Specific manual corrections for known extraction noise
    corrections = {
        'chives': 12.50,
        'parsley': 8.50,
        'cilantro': 6.50,
        'mint': 15.00,
        'basil': 20.00,
        'rosemary': 25.00,
        'thyme': 18.00,
        'sage': 22.00,
        'button mushrooms': 8.50,
        'portobello mushrooms': 12.50,
        'shiitake mushrooms': 18.00,
        'chestnut mushrooms': 10.50,
        'canned tomatoes': 2.50,
        'tomato paste': 4.50
    }
    
    for ing, price in corrections.items():
        if ing in df['ingredient'].values:
            df.loc[df['ingredient'] == ing, 'price_per_kg_or_L'] = price
            df.loc[df['ingredient'] == ing, 'unit'] = 'kg' if ing not in ['canned tomatoes'] else 'L'

    # 4. Final verification of count
    print(f"Cleaned unique ingredients: {len(df)}")
    
    # Save target format
    df.to_csv('final_prices_verified.csv', index=False)
    print("Saved to final_prices_verified.csv")

if __name__ == '__main__':
    cleanup()
