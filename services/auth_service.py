import streamlit as st
import streamlit_authenticator as stauth

from repositories.user_repository import UserRepository


GLOBAL_ROLE_ORDER = {
    "VIEWER": 1,
    "CONSULTANT": 2,
    "MANAGER": 3,
    "ADMIN": 4,
}


PROJECT_ROLE_ORDER = {
    "PROJECT_VIEWER": 1,
    "PROJECT_CONSULTANT": 2,
    "PROJECT_MANAGER": 3,
    "PROJECT_OWNER": 4,
}


def get_authenticator(force_reload: bool = False):
    """
    Create the streamlit-authenticator object only once per Streamlit session.

    This avoids duplicate internal Streamlit keys such as 'init'.
    """

    if force_reload or "authenticator" not in st.session_state:
        user_repo = UserRepository()
        credentials = user_repo.build_authenticator_credentials()

        cookie_name = st.secrets["auth_cookie"]["name"]
        cookie_key = st.secrets["auth_cookie"]["key"]
        cookie_expiry_days = int(st.secrets["auth_cookie"].get("expiry_days", 1))

        st.session_state["authenticator"] = stauth.Authenticate(
            credentials,
            cookie_name,
            cookie_key,
            cookie_expiry_days,
        )

    return st.session_state["authenticator"]


def login_required() -> dict:
    """
    Require login once and store current user in session_state.

    Important:
    - Do not instantiate authenticator repeatedly.
    - Do not call authenticator.login() again after authentication is already confirmed.
    """

    authenticator = get_authenticator()

    authentication_status = st.session_state.get("authentication_status")

    if authentication_status is not True:
        try:
            authenticator.login(location="main")
        except TypeError:
            # Compatibility with older streamlit-authenticator versions.
            authenticator.login("Login", "main")

    authentication_status = st.session_state.get("authentication_status")
    username = st.session_state.get("username")
    name = st.session_state.get("name")

    if authentication_status is False:
        st.error("Username or password is incorrect.")
        st.stop()

    if authentication_status is None:
        st.warning("Please log in to continue.")
        st.stop()

    if not username:
        st.error("Login succeeded but username was not found in session.")
        st.stop()

    username = username.strip().lower()

    user_repo = UserRepository()
    user = user_repo.get_user_by_username(username)

    if not user:
        st.error("User profile not found in app_users.")
        st.stop()

    if user.get("status") != "ACTIVE":
        st.error("Your account is disabled. Please contact the administrator.")
        st.stop()

    # Avoid updating last_login_at on every Streamlit rerun.
    login_marker_key = f"last_login_recorded_{username}"

    if not st.session_state.get(login_marker_key):
        user_repo.update_last_login(username)
        st.session_state[login_marker_key] = True

    st.session_state["current_user"] = {
        "username": username,
        "name": name or user.get("display_name") or username,
        "email": user.get("email"),
        "global_role": user.get("global_role") or "VIEWER",
    }

    return st.session_state["current_user"]


def logout_button(location: str = "sidebar") -> None:
    """
    Logout using streamlit-authenticator so the auth cookie is cleared.

    This should be called only once per app run, ideally from app.py via show_user_sidebar().
    """

    authentication_status = st.session_state.get("authentication_status")

    if authentication_status is not True:
        return

    authenticator = get_authenticator()

    try:
        authenticator.logout(
            button_name="Logout",
            location=location,
            key=f"logout_button_{location}",
        )

    except TypeError:
        # Compatibility with older streamlit-authenticator versions
        try:
            authenticator.logout("Logout", location, key=f"logout_button_{location}")
        except TypeError:
            authenticator.logout("Logout", location)

    except Exception as exc:
        # Avoid breaking the app during rerun after logout
        if "User must be logged in" in str(exc):
            clear_auth_session()
            if "authenticator" in st.session_state:
                del st.session_state["authenticator"]
            st.rerun()

        raise

    # If logout changed auth state during this run, clean app-level state too.
    if st.session_state.get("authentication_status") is not True:
        clear_auth_session()

        if "authenticator" in st.session_state:
            del st.session_state["authenticator"]

        st.rerun()


def get_current_user() -> dict | None:
    return st.session_state.get("current_user")


def current_username() -> str | None:
    user = get_current_user()
    return user.get("username") if user else None


def current_global_role() -> str:
    user = get_current_user() or {}
    return user.get("global_role") or "VIEWER"


def has_global_role_at_least(required_role: str) -> bool:
    current = current_global_role()

    return GLOBAL_ROLE_ORDER.get(current, 0) >= GLOBAL_ROLE_ORDER.get(required_role, 0)


def require_global_role(required_role: str) -> None:
    if not has_global_role_at_least(required_role):
        st.error(f"Access denied. Required role: {required_role}.")
        st.stop()


def show_user_sidebar() -> None:
    authentication_status = st.session_state.get("authentication_status")
    user = get_current_user()

    if authentication_status is not True or not user:
        return

    with st.sidebar:
        st.markdown("### User")
        st.write(user.get("name"))
        st.caption(f"Username: {user.get('username')}")
        st.caption(f"Role: {user.get('global_role')}")

        logout_button(location="sidebar")


def has_project_role_at_least(project_id: str, required_project_role: str) -> bool:
    username = current_username()

    if not username:
        return False

    if has_global_role_at_least("ADMIN"):
        return True

    from repositories.user_repository import UserRepository

    user_repo = UserRepository()
    project_role = user_repo.get_project_role(project_id, username)

    if not project_role:
        return False

    return PROJECT_ROLE_ORDER.get(project_role, 0) >= PROJECT_ROLE_ORDER.get(
        required_project_role,
        0,
    )


def require_project_role(project_id: str, required_project_role: str) -> None:
    if not has_project_role_at_least(project_id, required_project_role):
        st.error(f"Access denied. Required project role: {required_project_role}.")
        st.stop()


def clear_auth_session() -> None:
    """
    Clear app-level authentication session state.
    Do not rely on this alone for logout, because it does not clear the auth cookie.
    """

    keys_to_clear = [
        "authentication_status",
        "username",
        "name",
        "current_user",
    ]

    for key in keys_to_clear:
        if key in st.session_state:
            del st.session_state[key]

    for key in list(st.session_state.keys()):
        if str(key).startswith("last_login_recorded_"):
            del st.session_state[key]
