import google.generativeai as genai

# Configure Gemini API
GEMINI_API_KEY = "AIzaSyApbmHT2wQrTPefErrLwdKi-zvxqO6XKog"
genai.configure(api_key=GEMINI_API_KEY)

def get_disease_info_from_gemini(symptoms, age, gender):
    """
    Get accurate disease information from Gemini API based on symptoms
    
    Args:
        symptoms (str): User's symptoms
        age (str): User's age
        gender (str): User's gender
    
    Returns:
        dict: Contains disease info and precautions
    """
    try:
        model = genai.GenerativeModel('gemini-pro')
        
        prompt = f"""You are a medical assistant. Based on the following information, provide the most likely medical condition(s) the person might have.

Patient Information:
- Age: {age}
- Gender: {gender}
- Symptoms: {symptoms}

Please provide:
1. The most likely disease/condition name
2. A brief description (2-3 sentences) of what this condition is
3. 4-5 recommended actions/precautions

Format your response as:
CONDITION: [Disease name]
DESCRIPTION: [Brief description]
PRECAUTIONS:
- [Action 1]
- [Action 2]
- [Action 3]
- [Action 4]
- [Action 5]

NOTE: This is for informational purposes only. Always consult a doctor for proper diagnosis and treatment."""

        response = model.generate_content(prompt)
        
        # Parse the response
        response_text = response.text
        
        # Extract disease condition
        if "CONDITION:" in response_text:
            condition_start = response_text.find("CONDITION:") + len("CONDITION:")
            condition_end = response_text.find("\n", condition_start)
            condition = response_text[condition_start:condition_end].strip()
        else:
            condition = "Unknown Condition"
        
        # Extract description
        if "DESCRIPTION:" in response_text:
            desc_start = response_text.find("DESCRIPTION:") + len("DESCRIPTION:")
            desc_end = response_text.find("PRECAUTIONS:", desc_start)
            description = response_text[desc_start:desc_end].strip()
        else:
            description = "Unable to determine description"
        
        # Extract precautions
        if "PRECAUTIONS:" in response_text:
            prec_start = response_text.find("PRECAUTIONS:") + len("PRECAUTIONS:")
            precautions = response_text[prec_start:].strip()
        else:
            precautions = "Please consult a medical professional"
        
        return {
            "condition": condition,
            "description": description,
            "precautions": precautions,
            "full_response": response_text
        }
    
    except Exception as e:
        return {
            "condition": "Error",
            "description": f"Unable to process request: {str(e)}",
            "precautions": "Please consult a healthcare professional",
            "full_response": str(e)
        }


if __name__ == "__main__":
    # Test the function
    result = get_disease_info_from_gemini("fever and cough", "25", "male")
    print(result)
