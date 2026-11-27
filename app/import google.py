import google.generativeai as genai
genai.configure(api_key="GEMINI_API_KEY")
model=genai.GenerativeModel('gemini-1.5-flash')
response = model.generate_text('you are intellegent machine tell me how machines are perform with example')
print(response.text)