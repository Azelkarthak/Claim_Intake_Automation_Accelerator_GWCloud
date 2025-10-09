from logging import root
from model import get_ai_content
import xml.etree.ElementTree as ET
from datetime import datetime, timezone,timedelta
import json


def verify_policy_details(policy_details,loss_date_str):
    try:
        # Fixed effective and expiration dates
        effective_date = (
        policy_details.get("included", {})
        .get("PolicyForm", [{}])[0]
        .get("attributes", {})
        .get("effectiveDate", None)
    )   
        expiration_date = (
        policy_details.get("included", {})
        .get("PolicyForm", [{}])[0]
        .get("attributes", {})
        .get("expirationDate", None)
    )

        print("Effective Date from Policy Details:", effective_date)
        print("Expiration Date from Policy Details:", expiration_date)

        # Get submission date as current UTC time
        sub_date = datetime.now(timezone.utc)

        # Normalize input date string
        if loss_date_str.endswith("Z"):
            loss_date_str = loss_date_str.replace("Z", "+00:00")

        # Convert to datetime objects
        eff_date = datetime.fromisoformat(effective_date)
        exp_date = datetime.fromisoformat(expiration_date)
        loss_date = datetime.fromisoformat(loss_date_str)

        # ✅ Nested check flow
        if eff_date <= sub_date <= exp_date:
            if eff_date <= loss_date <= exp_date:
                return "Valid"
            else:
                return "PolicyInvalid"
        else:
            six_months_after_exp = exp_date + timedelta(days=180)
            if sub_date <= six_months_after_exp:
                if eff_date <= loss_date <= exp_date:
                    return "Eligible"
                else:
                    return "PolicyInvalid"
            else:
                if eff_date <= loss_date <= exp_date:
                    return "Not Eligible"
                else:
                    return "PolicyInvalid"

    except Exception as e:
        return f"Error: {str(e)}"