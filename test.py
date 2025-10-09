from datetime import datetime, timezone, timedelta

def verify_policy_details(submission_date_str, loss_date_str):
    try:
        # Fixed effective and expiration dates
        effective_date = "2025-01-01T00:00:00+00:00"
        expiration_date = "2026-01-01T00:00:00+00:00"

        # Normalize input date strings
        if submission_date_str.endswith("Z"):
            submission_date_str = submission_date_str.replace("Z", "+00:00")
        if loss_date_str.endswith("Z"):
            loss_date_str = loss_date_str.replace("Z", "+00:00")

        # Convert to datetime objects
        eff_date = datetime.fromisoformat(effective_date)
        exp_date = datetime.fromisoformat(expiration_date)
        sub_date = datetime.fromisoformat(submission_date_str)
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


if __name__ == "__main__":
    
    # Ask user for submission date and loss date
    submission_date_input = input("Enter Submission Date (YYYY-MM-DD): ").strip() + "T00:00:00+00:00"
    loss_date_input = input("Enter Loss Date (YYYY-MM-DD): ").strip() + "T00:00:00+00:00"
    
    status = verify_policy_details(submission_date_input, loss_date_input)
    print(f"Policy Check Status: {status}")
