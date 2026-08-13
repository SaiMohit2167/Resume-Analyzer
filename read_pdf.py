import fitz

pdf_path = r'C:\Users\saimo\Downloads\Ai - Capstone  (1).pdf'
doc = fitz.open(pdf_path)
text = ''
for page in doc:
    text += page.get_text()
doc.close()

with open('pdf_content.txt', 'w', encoding='utf-8') as f:
    f.write(text)

print(f"Written {len(text)} chars to pdf_content.txt")
