import random
import json
import torch

import math
import geocoder
import re
import google.generativeai as genai

from model_chat import RNNModel  # Import the RNN model
from nltk_utils import bag_of_words, tokenize

# Configure Gemini API
GEMINI_API_KEY = "AIzaSyApbmHT2wQrTPefErrLwdKi-zvxqO6XKog"
genai.configure(api_key=GEMINI_API_KEY)

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

with open('intents.json', 'r') as json_data:
    intents = json.load(json_data)

FILE = "data_rnn.pth" 
data = torch.load(FILE)

input_size = data["input_size"]
hidden_size = data["hidden_size"]
output_size = data["output_size"]
num_layers = data["num_layers"]  # Add the number of layers used in your RNN model
all_words = data['all_words']
tags = data['tags']
model_state = data["model_state"]

model = RNNModel(input_size, hidden_size, output_size, num_layers).to(device)
model.load_state_dict(model_state)
model.eval()

bot_name = "Sam"

# Symptom keyword mapping for better natural language understanding
symptom_keywords = {
    "headache": ["headache", "head pain", "migraine", "severe headache", "head ache"],
    "fever": ["fever", "high temperature", "feeling hot", "temperature", "hot"],
    "cough": ["cough", "coughing", "persistent cough", "dry cough", "wet cough"],
    "cold": ["cold", "common cold", "flu", "influenza", "runny nose"],
    "chest pain": ["chest pain", "chest tightness", "chest discomfort", "sharp chest pain", "chest ache"],
    "shortness of breath": ["shortness of breath", "difficulty breathing", "breathlessness", "breathless", "can't breathe"],
    "dizziness": ["dizziness", "dizzy", "vertigo", "lightheaded", "light headed"],
    "nausea": ["nausea", "feeling sick", "feel sick", "nauseated", "want to vomit"],
    "vomiting": ["vomiting", "throwing up", "vomit", "throw up"],
    "fatigue": ["fatigue", "tired", "exhausted", "tired", "fatigued", "weak", "weakness"],
    "pain": ["pain", "ache", "hurts", "hurting", "sore", "hurt", "painful"],
    "bloating": ["bloating", "bloated", "abdominal bloating", "swollen"],
    "stomach pain": ["stomach pain", "abdominal pain", "belly pain", "stomach ache", "stomach cramp", "abdominal cramp"],
    "rash": ["rash", "skin rash", "itchy skin", "skin irritation", "itching", "itchy"],
    "runny nose": ["runny nose", "nasal congestion", "congestion", "stuffy nose", "nose runny"],
    "sneezing": ["sneezing", "sneezing fits", "continuous sneezing", "sneeze"],
    "chill": ["chill", "chills", "feeling cold", "shivering", "shiver"],
    "leg pain": ["leg pain", "leg ache", "leg cramp", "ankle pain", "ankle ache", "knee pain", "knee ache", "foot pain"],
    "back pain": ["back pain", "back ache", "lower back pain", "upper back pain"],
    "joint pain": ["joint pain", "joint ache", "joint stiffness", "stiff joints"],
    "muscle pain": ["muscle pain", "muscle ache", "muscle cramp", "muscle soreness"],
}

def normalize_symptoms(msg):
    """Convert natural language symptoms to more recognizable format"""
    msg_lower = msg.lower()
    found_symptoms = []
    
    for symptom_group, keywords in symptom_keywords.items():
        for keyword in keywords:
            if keyword in msg_lower:
                found_symptoms.append(symptom_group)
                break
    
    return found_symptoms

def get_gemini_disease_analysis(symptoms, age="", gender=""):
    """
    Get accurate disease information from Gemini API
    """
    try:
        model = genai.GenerativeModel('gemini-pro')
        
        age_info = f"Age: {age}" if age else ""
        gender_info = f"Gender: {gender}" if gender else ""
        
        prompt = f"""You are a helpful medical information assistant. A patient reports the following:

{age_info}
{gender_info}
Symptoms: {symptoms}

Based on these symptoms, provide:
1. The most likely medical condition(s) 
2. Brief description of what this condition is
3. Recommended actions and precautions

Format your response clearly with sections for CONDITION, DESCRIPTION, and PRECAUTIONS.

IMPORTANT: Always remind that this is for informational purposes only and they should consult a healthcare professional for proper diagnosis and treatment."""

        response = model.generate_content(prompt, safety_settings=[
            {"category": "HARM_CATEGORY_UNSPECIFIED", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"}
        ])
        
        response_text = response.text
        return response_text
    
    except Exception as e:
        return f"I apologize, but I'm unable to analyze your symptoms at the moment. Please try again or consult a healthcare professional. Error: {str(e)}"

def get_response(msg):
    sentence = tokenize(msg)
    tokens_lower = [w.lower() for w in sentence]
    msg_lower = msg.lower()

    # Detect patterns like "I am Ram" or "I'm Ram" as a name input before age detection
    # Use regex to catch both "I am <name>" and contractions (I'm, Im, I’m)
    m = re.search(r"\bi\s+am\s+([A-Za-z]+)\b", msg, re.IGNORECASE)
    if not m:
        m = re.search(r"\bi['’]?m\s+([A-Za-z]+)\b", msg, re.IGNORECASE)
    if m:
        user_name = m.group(1).capitalize()
        res = f"Hi {user_name} please say your age."
        return ["name", res]
    
    # CHECK GENDER FIRST - before checking for single word names
    if ("male" in tokens_lower) or ("female" in tokens_lower) or ("man" in tokens_lower) or ("woman" in tokens_lower):
        for wor in sentence:
            if (wor.lower() == "male") or (wor.lower() == "female") or (wor.lower() == "man") or (wor.lower() == "woman"):
                user_gender = wor.lower()
                res = "Tell the symptoms you have to know about potential conditions."
                return ["gender", res]
    
    # Check if single word and starts with capital letter - likely a name (but NOT if it's a gender keyword)
    excluded_names = ["male", "female", "man", "woman"]
    if len(sentence) == 1 and len(sentence[0]) > 0 and sentence[0][0].isupper() and sentence[0].isalpha() and len(sentence[0]) > 2 and sentence[0].lower() not in excluded_names:
        user_name = sentence[0].capitalize()
        res = f"Hi {user_name} please say your age."
        return ["name", res]
    
    if ("name" in sentence) or ("this is" in msg_lower) :
        for wor in sentence:
            if (wor.lower() != "my") and (wor.lower() != "is") and (wor.lower() != "name") and (wor.lower() != "i") and (wor.lower() != "am") and (wor.lower() != "this"):
                user_name = wor.capitalize()
                res = "Hi " + user_name + " please say your age."
                return ["name", res]
    
    # Now check for age - only if gender wasn't detected
    if any(word.isdigit() for word in sentence):
        for wor in sentence:
            if wor.isdigit():
                user_age = wor
                res = "What is your gender?"
                return ["age", res]
    
    if ("yes" in tokens_lower) or (("medical" in sentence) and "center" in sentence) or ("hospital" in sentence) or ("hospitals" in sentence) or ("clinic" in sentence):
        li = centres()
        return li

    # Check for specific symptom keywords BEFORE using the model
    # But skip if it's just a single word (to avoid false symptom detection like "Ram" being treated as a symptom)
    detected_symptoms = []
    if len(sentence) > 1 or any(len(word) > 3 for word in sentence):  # Only check if multiple words or longer words
        for symptom_group, keywords in symptom_keywords.items():
            for keyword in keywords:
                if keyword in msg_lower:
                    detected_symptoms.append(symptom_group)
                    break
    
    # If symptom keywords detected, use Gemini API for accurate analysis
    if detected_symptoms:
        symptom_str = msg  # Use the full user message for better analysis
        
        # Get analysis from Gemini API with user context (age, gender if available)
        gemini_response = get_gemini_disease_analysis(symptom_str)
        
        # Return Gemini's analysis as the response
        return ["disease", gemini_response]

    X = bag_of_words(sentence, all_words)
    X = torch.tensor(X).unsqueeze(0).to(device)

    output = model(X)
    _, predicted = torch.max(output, dim=1)

    tag = tags[predicted.item()]

    probs = torch.softmax(output, dim=1)
    prob = probs[0][predicted.item()]

    # Use threshold of 0.3 for better conversational understanding
    if prob.item() > 0.3:
        for intent in intents['intents']:
            if intent["tag"] == tag:
                if tag in ["greeting", "goodbye","work","who","Thanks","joke", "name", "age", "gender"]:
                    return [intent['tag'], intent['responses']]
                return [intent['tag'], intent['responses'], intent.get('Precaution', 'No precautions available')]

    return ["not_understand","I do not understand. Can you please rephrase the sentence?"]

def centres():
    # Function to calculate the Haversine distance between two points
    def haversine(lat1, lon1, lat2, lon2):
        # Radius of the Earth in kilometers
        R = 6371.0

        # Convert latitude and longitude from degrees to radians
        lat1 = math.radians(lat1)
        lon1 = math.radians(lon1)
        lat2 = math.radians(lat2)
        lon2 = math.radians(lon2)

        # Haversine formula
        dlon = lon2 - lon1
        dlat = lat2 - lat1

        a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        # Calculate the distance
        distance = R * c
        return distance

    # Get your current location based on your IP address
    location = geocoder.ip('me')

    # Given location (latitude and longitude)
    given_location = location.latlng  # Replace with your desired location

    # Load the JSON data
    with open("medical_centers.json", "r") as json_file:
        medical_centers = json.load(json_file)

    # Calculate distances to all medical centers
    distances_to_centers = []

    for center in medical_centers["intents"]:
        center_location = center["location"]
        distance = haversine(given_location[0], given_location[1], center_location[0], center_location[1])
        distances_to_centers.append((center["tag"], distance))

    # Sort the list of distances in ascending order
    distances_to_centers.sort(key=lambda x: x[1])

    l = ["center"]


    for i, (center_name, distance) in enumerate(distances_to_centers[:5], start=1):
        for center in medical_centers["intents"]:
            if center["tag"] == center_name:
                l.append([center_name, (str(round(distance, 2))+'km'), center["Address"]])
    return l


if __name__ == "__main__":
    print("Let's chat! (type 'quit' to exit)")
    while True:
        sentence = input("You: ")
        if sentence == "quit":
            break

        resp = get_response(sentence)
        print("Bot:", resp)
