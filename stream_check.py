from datasets import load_dataset

ds = load_dataset('VietAI/vi_pubmed', streaming=True)
print(ds)
print('pubmed22 sample:', next(iter(ds['pubmed22'])))