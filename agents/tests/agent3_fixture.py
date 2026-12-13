from agent3_support_planner.schemas import SupportPlannerInput
input_data = {
    "case_id": "CASE-001",

    "student_support_profile": {
        "school_level": "Secondary",

        "support_categories": [
            "ATTENDANCE_ACCESS",
            "LEARNING_SUPPORT"
        ],

        "observed_signals": [
            "Declining attendance",
            "Declining mathematics performance"
        ],

        "review_category": "NEEDS_FURTHER_REVIEW",

        "risk_score": 0.78
    },

    "confirmed_factors": [
        {
            "factor_id": "F-001",
            "factor": "Transportation difficulty",
            "source": "Family survey",
            "evidence": "Family reported transportation difficulties"
        },
        {
            "factor_id": "F-002",
            "factor": "Mathematics learning difficulty",
            "source": "Teacher survey",
            "evidence": "Teacher reported difficulties in mathematics"
        }
    ],

    "student_needs": [
        {
            "need_id": "N-001",
            "need": "Improve access to school",
            "linked_factor": "F-001"
        },
        {
            "need_id": "N-002",
            "need": "Receive additional mathematics support",
            "linked_factor": "F-002"
        }
    ],

    "existing_support": [
        {
            "support_id": "S-001",
            "support": "No mathematics tutoring currently recorded",
            "responsible_role": None,
            "status": "UNKNOWN"
        }
    ],

    "constraints": [
        "Transportation assistance availability is unknown"
    ],

    "unknown_information": [
        "Availability of transportation assistance",
        "Availability of mathematics tutoring"
    ]
}


def _unused():
    v = SupportPlannerInput(**input_data)
    assert v.case_id == "CASE-001"
