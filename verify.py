from datetime import datetime
import requests
import json

# Function to validate claim based on policy number and loss date with a 24-hour threshold
def validate_claim(policy_number, loss_date, primary_insured_name):
    try:
        get_claim_url = "https://mock-ea92e9c1015345a184f6b55cbbd6074e.mock.insomnia.run/rest/claim/v1/search/claims-v2"

        payload = json.dumps({
            "data": {
                "attributes": {
                    "policyNumber": str(policy_number)
                }
            }
        })
        headers = {
            'Content-Type': 'application/json'
        }

        response = requests.request("POST", get_claim_url, headers=headers, data=payload)

        if response.status_code == 200:
            claimData = response.json()
            payloadLossDate = claimData["data"][0]["attributes"]["lossDate"]
            payloadPolicyNumber = claimData["data"][0]["attributes"]["policyNumber"]
            payloadprimaryInsured = claimData["data"][0]["attributes"]["insuredName"]
            
            # Convert strings to datetime objects
            payloadLossDate = parse_iso_datetime(payloadLossDate)
            loss_date = parse_iso_datetime(loss_date)
            payloadLossDate = payloadLossDate.date()
            loss_date = loss_date.date()

            print("Payload Loss Date:", payloadLossDate)
            print("Input Loss Date:", loss_date)
            print("Payload Primary Insured:", payloadprimaryInsured)
            print("Input Primary Insured:", primary_insured_name)

            if payloadLossDate == loss_date and payloadprimaryInsured == primary_insured_name:
                claimNumber = claimData["data"][0]["attributes"]["claimNumber"]
                claimStatus = claimData["data"][0]["attributes"]["status"]["name"]
                return {
                    "PolicyNumber": payloadPolicyNumber,
                    "ClaimNumber": claimNumber,
                    "LossDate": payloadLossDate.isoformat(),
                    "ClaimStatus": claimStatus,
                    "Status": "Duplicate"
                } 
            else:
                return {"Status": "New"}
        else:
            return f"API Error: {response.status_code}"

    except Exception as e:
        return f"Error: {str(e)}"


def parse_iso_datetime(dt_str):
    formats = ["%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ"]
    for fmt in formats:
        try:
            return datetime.strptime(dt_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Invalid datetime format: {dt_str}")


