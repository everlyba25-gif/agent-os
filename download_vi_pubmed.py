#!/usr/bin/env python3
"""
Download VietAI/vi_pubmed dataset from Hugging Face
"""
from datasets import load_dataset
import os

def main():
    # Create data directory
    data_dir = "/Users/dmhoang/.gemini/antigravity/scratch/agent-os/data/vi_pubmed"
    os.makedirs(data_dir, exist_ok=True)
    
    print(f"Downloading VietAI/vi_pubmed dataset...")
    print(f"Save to: {data_dir}")
    
    # Load dataset
    dataset = load_dataset("VietAI/vi_pubmed", cache_dir=data_dir)
    
    print(f"\nDataset structure:")
    print(dataset)
    
    # Show splits info
    for split_name, split_data in dataset.items():
        print(f"\n--- {split_name} ---")
        print(f"  Samples: {len(split_data)}")
        print(f"  Features: {split_data.features}")
        print(f"  First sample:")
        for key, value in split_data[0].items():
            if isinstance(value, str) and len(value) > 100:
                print(f"    {key}: {value[:100]}...")
            else:
                print(f"    {key}: {value}")
    
    # Save to disk in multiple formats
    print(f"\nSaving to disk...")
    
    # Save as Arrow (native format, fast)
    dataset.save_to_disk(os.path.join(data_dir, "arrow"))
    print(f"  Saved Arrow format to {data_dir}/arrow")
    
    # Save as JSONL
    for split_name, split_data in dataset.items():
        jsonl_path = os.path.join(data_dir, f"{split_name}.jsonl")
        split_data.to_json(jsonl_path, force_ascii=False)
        print(f"  Saved {split_name} to {jsonl_path}")
    
    # Save as CSV (if small enough)
    for split_name, split_data in dataset.items():
        if len(split_data) <= 100000:  # Only for smaller splits
            csv_path = os.path.join(data_dir, f"{split_name}.csv")
            split_data.to_csv(csv_path)
            print(f"  Saved {split_name} to {csv_path}")
    
    print(f"\n✅ Done! Dataset saved to {data_dir}")

if __name__ == "__main__":
    main()