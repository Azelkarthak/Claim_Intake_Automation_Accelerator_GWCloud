import re
import traceback
import html
import requests
import json
from flask import Flask, request, jsonify
from bs4 import BeautifulSoup
from utils import verify_policy_details
from dbOperations import init_db, store_conversation, validate_conversation_id, get_conversation_body
from verify import validate_claim
from policy_service import getPolicyDetails
from model import get_ai_content

# Create Flask app
app = Flask(__name__)
init_db()

@app.route("/rest/v1/createClaim", methods=["POST"])
def create_claim():
    policy_number = None
    try:
        
        conversation_id = request.headers.get("ConversationID")
        if not conversation_id and request.is_json:
            conversation_id = request.json.get("ConversationID")

        # Extract and clean HTML content
        html_content = request.get_data(as_text=True)
        soup = BeautifulSoup(html_content, "html.parser")
        plain_text = soup.get_text(separator=" ")
        decoded_text = html.unescape(plain_text)
        cleaned_text = re.sub(r'(\\n|/n|\n|\r)', ' ', decoded_text)
        cleaned_text = re.sub(r'\s+', ' ', cleaned_text).strip()


        if not validate_conversation_id(conversation_id):
            # Extract policy details
            policy_number, loss_date = extract_policy_details(cleaned_text)

            # Call external policy service
            policy_details, primary_insured_id, primary_insured_name = getPolicyDetails(policy_number)
            if policy_details is None:
                return jsonify({
                    "claimNumber": None,
                    "policyNumber": policy_number,
                    "message": "Policy Number is Invalid or Policy Does Not Exist",
                    "action": "InvalidPolicy"
                }), 200
            
            # Function to verify if the policy is expired or not using the policy details
            policy_status = verify_policy_details(policy_details,loss_date)
            print("Policy Status:", policy_status)
            if policy_status =="PolicyInvalid":
                return jsonify({
                    "claimNumber": None,
                    "policyNumber": policy_number,
                    "message": "Policy is Expired or Invalid",
                    "action": "PolicyExpired"
                }), 200
            elif policy_status == "Not Eligible":
                return jsonify({
                    "claimNumber": None,
                    "policyNumber": policy_number,
                    "message": "Policy is Not Eligible for Claim",
                    "action": "NotEligible"
                }), 200
            
            # Call function to validate duplicate claims
            claimResult = validate_claim(policy_number, loss_date, primary_insured_name)
            print("Claim Result:", claimResult)
            
            if claimResult is None or claimResult.get("Status") == "New":
                print("Proceeding to create claim...")
                return attemptClaimCreation(cleaned_text, primary_insured_id, policy_number, loss_date)
                
            elif claimResult.get("Status") == "Duplicate":
                store_conversation(conversation_id, cleaned_text)
                return jsonify({
                    "policyNumber": claimResult.get("PolicyNumber"),
                    "claimNumber": claimResult.get("ClaimNumber"),
                    "lossDate": claimResult.get("LossDate"),
                    "claimStatus": claimResult.get("ClaimStatus"),
                    "message": "Duplicate Claim Found",
                    "action": "DuplicateClaim"
                }), 200
        # Follow-up email in an existing conversation
        else:
            # Logic to be written for follow-up email i.e for duplicate claim creation
            if "proceed" in cleaned_text.lower():
                body = get_conversation_body(conversation_id)
            print("[DEBUG] Retrieved body for FollowUp:", body)
            if body:
                # Extract policy details
                policy_number, loss_date = extract_policy_details(body)

                # Call external policy service
            policy_details, primary_insured_id, primary_insured_name = getPolicyDetails(policy_number)
            if policy_details is None:
                return jsonify({
                    "claimNumber": None,
                    "policyNumber": policy_number,
                    "message": "Policy Number is Invalid or Policy Does Not Exist",
                    "action": "InvalidPolicy"
                }), 200
            
            # Function to verify if the policy is expired or not using the policy details
            policy_status = verify_policy_details(policy_details,loss_date)
            print("Policy Status:", policy_status)
            if policy_status =="PolicyInvalid":
                return jsonify({
                    "claimNumber": None,
                    "policyNumber": policy_number,
                    "message": "Policy is Expired or Invalid",
                    "action": "PolicyExpired"
                }), 200
            elif policy_status == "Not Eligible":
                return jsonify({
                    "claimNumber": None,
                    "policyNumber": policy_number,
                    "message": "Policy is Not Eligible for Claim",
                    "action": "NotEligible"
                }), 200

            return attemptClaimCreation(body, primary_insured_id, policy_number, loss_date)

            
    except Exception as e:
        traceback.print_exc()
        return jsonify({
            "error": "Exception occurred during claim creation",
            "message": str(e),
            "policyNumber": policy_number
        }), 500


# Function to call the policy details API and extract the policy number and loss date using Gen AI
def extract_policy_details(text):

    # Prompt AI to extract the policy number
    prompt = f"""From the following text, extract the policy details in text format. Eg: "PolicyNumber": "12312312", "LossDate":"2025-07-22T22:30:00.000Z". Do not return anything else.\n\n{text}"""
    policy = get_ai_content(prompt)

    # Extract policy number using regex
    match = re.search(r'"PolicyNumber":\s*"([A-Za-z0-9]+)"', policy)
    if not match:
        
        return None,None

    policy_number = match.group(1)

    # Extract loss date using regex
    match_loss_date = re.search(r'"LossDate":\s*"([\d\-T:\.Z]+)"', policy)
    if not match_loss_date:
    
        return None, None

    loss_date = match_loss_date.group(1)

    return policy_number, loss_date

def attemptClaimCreation(cleaned_text, primary_insured_id, policy_number, loss_date):
    """Helper to retry claim creation up to 3 times."""
    claim_number = None
    for attempt in range(3):
        response_payload = generate_response(cleaned_text, primary_insured_id, policy_number, loss_date)
        print(response_payload)
        createClaimResponse = createClaim(response_payload)

        if createClaimResponse.status_code in [200, 201]:
            response_json = createClaimResponse.json()
            claim_number = response_json["data"][0]["attributes"]["claimNumber"]
            return jsonify({
                "claimNumber": claim_number,
                "policyNumber": policy_number,
                "message": "Claim Created Successfully",
                "action": "ClaimCreated"
            }), 200

    return jsonify({
        "claimNumber": claim_number,
        "policyNumber": policy_number,
        "message": "Failed"
    }), createClaimResponse.status_code

def generate_response(user_input, primary_insured_id, policy_number, loss_date):
    # Load claim template
    with open('draftClaimTemplate.json', 'r') as f:
        draftClaimTemplate = json.load(f)

    prompt = f"""
You are a professional insurance claim assistant.

Your task is to extract structured claim information from the user's free-text claim description and populate a valid JSON object.

---

Context:

You will receive:
- A **free-text claim description** (from user or email).
- A **draftClaimTemplate** JSON schema to fill.

---

Instructions:

1. **Extract structured data** only if confidently inferable from the claim description.
2. Always populate:
   - `"lossDate"` → Use the given function parameter (`loss_date`) in ISO 8601 format with timezone offset (e.g., `"2024-06-19T00:00:00+05:30"`).
   - `"policyNumber"` → Use the given function parameter (`policy_number`).
   - `"reporter.id"` → Use the given function parameter (`primary_insured_id`).
3. For `"lossLocation"`:
   - Extract address, city, postalCode, and state if mentioned in the description.
   - If postal code is not present, search from the internet using the city and state and assign it.
---

Output:
Return **only a valid structured JSON object** with human-readable formatting. 
Do not add explanations, extra text, or assumptions.

---

Claim Information:{user_input}
loss_date: {loss_date}
policy_number: {policy_number}
primary_insured_id: {primary_insured_id}

---

Fill out the below template using only values inferred from above:
{draftClaimTemplate}
"""


    
    response = get_ai_content(prompt)

    if not response:
        raise ValueError("Failed to get a valid response from the AI.")

    # Extract JSON from the AI response
    extracted_json = extract_json_from_response(response)

    
    return extracted_json


def extract_json_from_response(response_data):
    match = re.search(r'```json\n(.*?)\n```', response_data, re.DOTALL)
    if match:
        json_str = match.group(1)
        try:
            json_obj = json.loads(json_str)
            return json_obj
        except json.JSONDecodeError as e:
            print("Invalid JSON:", e)
    else:
        print("No JSON block found.")
    return None


# Method to create claim by calling the claim creation API
def createClaim(response):

    create_claim_url = "https://mock-2b62ffa0aae5486eb41a3318bf71a677.mock.insomnia.run/cc/rest/claims/v1/claim"

    payload = json.dumps(response)

    draft_claim_response = requests.request("POST", create_claim_url, data=payload)

    if draft_claim_response.status_code == 200:
        draft_claim_data = draft_claim_response.json()
        claim_id = draft_claim_data["data"][0]["attributes"]["claimId"]

        submit_claim_url = f"https://mock-2b62ffa0aae5486eb41a3318bf71a677.mock.insomnia.run/cc/rest/claims/v1/{claim_id}/submit"

        claim_response = requests.request("POST", submit_claim_url)


    return claim_response

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
