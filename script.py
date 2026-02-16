


"""
Utility test script for SmartOrder demo project.

This script is used for quick manual testing of repository/service functions
without running the full Flask application.
"""

import traceback

from module.branch.branch_repo import get_tenant_branch_img


def test_get_tenant_branch_img(user_id: int, branch_id: int) -> None:
    """Test fetching tenant branch image by user and branch id."""
    print(f"[TEST] Fetching branch image (user_id={user_id}, branch_id={branch_id})")

    try:
        result = get_tenant_branch_img(user_id, branch_id)
        print("[RESULT]", result)
    except Exception as exc:
        print("[ERROR]", exc)
        traceback.print_exc()


if __name__ == "__main__":
    # You can change parameters below for quick testing
    TEST_USER_ID = 7
    TEST_BRANCH_ID = 3

    test_get_tenant_branch_img(TEST_USER_ID, TEST_BRANCH_ID)

