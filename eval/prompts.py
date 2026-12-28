"""The words sent to Patram for the public benchmark. Bills use the app's own prompts, in app/reader.py and app/closer.py."""
RECEIPT = """Read this receipt.
Return only a JSON object with these keys:
"items": an array with one object per item bought, top to bottom, with these keys: "name", "count", "price". "price" is the amount charged for that line.
"total": the final amount to pay.
Copy the text exactly as printed. Do not correct, complete or calculate anything.
If a value is missing or you cannot read it clearly, use null. Do not guess."""
