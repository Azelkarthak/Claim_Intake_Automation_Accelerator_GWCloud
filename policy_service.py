import json
import requests

def getPolicyDetails(policy_number):
    """
    Fetch policy details and primary insured ID for a given policy number.
    
    Handles both list/dict 'data' structures returned by the API.
    Returns: (policy_details_dict, primary_insured_id) or None if failed.
    """
    # 1️⃣ Search for policy to get policy ID
    search_url = "https://mock-834ad0e5f34d45ffb14ac82c1cd33990.mock.insomnia.run/pc/rest/policy/v1/search/policies"
    payload = json.dumps({
        "data": {
            "attributes": {
                "policyNumber": str(policy_number)
            }
        }
    })
    headers = {'Content-Type': 'application/json'}

    try:
        response = requests.post(search_url, headers=headers, data=payload)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"[ERROR] Failed to search policy: {e}")
        return None

    policy_data = response.json()
    data = policy_data.get("data")

    # Handle both list and dict responses
    if isinstance(data, list) and len(data) > 0:
        attributes = data[0].get("attributes", {})
    elif isinstance(data, dict):
        attributes = data.get("attributes", {})
    else:
        print("[ERROR] 'data' field is empty or invalid")
        return None

    # Extract policy_id and primary_insured_id safely
    policy_id = attributes.get("policyId") or attributes.get("policyNumber")


    

    # Fetch full policy details
    detail_url = f"https://mock-ea92e9c1015345a184f6b55cbbd6074e.mock.insomnia.run/pc/rest/policy/v1/policies/{policy_id}"

    try:
        detail_response = requests.get(detail_url)
        detail_response.raise_for_status()
    except requests.RequestException as e:
        print(f"[ERROR] Failed to fetch policy details: {e}")
        return None

    policy_details = detail_response.json()
    primary_insured_id = (
        policy_details.get("data", {})
        .get("attributes", {})
        .get("primaryInsured", {})
        .get("id", None)
    )
    primary_insured_name = (
        policy_details.get("data", {})
        .get("attributes", {})
        .get("primaryInsured", {})
        .get("displayName", None)
    )
    print(f"[DEBUG] Extracted Policy ID: {policy_id}, Primary Insured ID: {primary_insured_id}")
    print(f"[DEBUG] Extracted Primary Insured Name: {primary_insured_name}")
    return policy_details, primary_insured_id, primary_insured_name
