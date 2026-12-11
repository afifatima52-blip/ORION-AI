
import os
import json
import requests
import pandas as pd
import streamlit as st


# =========================================================
# ORION AI CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="ORION AI | Enterprise Data Science",
    page_icon="🔷",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = os.getenv(
    "ORION_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


# =========================================================
# SESSION STATE
# =========================================================

DEFAULTS = {
    "token": None,
    "user": None,
    "page": "Overview",
    "last_analysis": None,
    "last_analysis_dataset": None,
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =========================================================
# CUSTOM DESIGN
# =========================================================

st.markdown("""
<style>

.stApp {
    background-color: #0b0b18;
    color: #f1f1ff;
}

[data-testid="stSidebar"] {
    background-color: #111126;
    border-right: 1px solid #29294b;
}

h1, h2, h3 {
    color: #a78bfa !important;
}

div[data-testid="stMetric"] {
    background: #17172e;
    border: 1px solid #34345c;
    padding: 18px;
    border-radius: 12px;
}

.stButton > button {
    background: linear-gradient(90deg, #6d28d9, #2563eb);
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
}

.stButton > button:hover {
    border: 1px solid #a78bfa;
    color: white;
}

div[data-testid="stForm"] {
    background: #15152b;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #303052;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# API FUNCTIONS
# =========================================================

def api_request(method, endpoint, **kwargs):

    headers = kwargs.pop("headers", {})

    if st.session_state.token:
        headers["Authorization"] = (
            f"Bearer {st.session_state.token}"
        )

    try:

        response = requests.request(
            method=method,
            url=f"{API_URL}{endpoint}",
            headers=headers,
            timeout=60,
            **kwargs
        )

        if response.status_code == 401:
            st.session_state.token = None
            st.session_state.user = None

        try:
            result = response.json()
        except ValueError:
            result = response.text

        return response.status_code, result

    except requests.exceptions.ConnectionError:

        return 0, (
            "Unable to connect to the backend. "
            "Please check that the FastAPI server is running."
        )

    except requests.exceptions.Timeout:

        return 0, "The request timed out."

    except requests.exceptions.RequestException as error:

        return 0, str(error)


def show_api_error(status, result):

    st.error(f"API Error ({status})")

    if isinstance(result, (dict, list)):
        st.json(result)
    else:
        st.write(result)


def get_list(data, key):

    if isinstance(data, list):
        return data

    if isinstance(data, dict):

        value = data.get(key, [])

        if isinstance(value, list):
            return value

    return []


def display_table(data):

    if isinstance(data, list) and data:

        st.dataframe(
            pd.json_normalize(data),
            use_container_width=True
        )

    elif isinstance(data, dict):

        st.json(data)

    else:

        st.info("No records available yet.")


# =========================================================
# DATASET HELPERS
# =========================================================

def get_dataset_id(dataset):

    if isinstance(dataset, dict):

        return (
            dataset.get("dataset_id")
            or dataset.get("id")
        )

    return None


def get_dataset_name(dataset):

    if isinstance(dataset, dict):

        return (
            dataset.get("filename")
            or dataset.get("name")
            or str(get_dataset_id(dataset))
        )

    return str(dataset)


# =========================================================
# MODEL HELPERS
# =========================================================

def get_model_id(model):

    if isinstance(model, dict):

        return (
            model.get("model_id")
            or model.get("id")
        )

    return None


def get_model_name(model):

    if isinstance(model, dict):

        return (
            model.get("model_name")
            or model.get("name")
            or str(get_model_id(model))
        )

    return str(model)


# =========================================================
# LOGIN AND REGISTRATION
# =========================================================

def login_page():

    st.markdown(
        "<h1 style='text-align:center;'>🔷 ORION AI</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<p style='text-align:center;'>"
        "Intelligent Enterprise Data Science Platform"
        "</p>",
        unsafe_allow_html=True
    )

    left, center, right = st.columns([1, 1.5, 1])

    with center:

        login_tab, register_tab = st.tabs(
            ["Login", "Create Account"]
        )

        # ---------------- LOGIN ----------------

        with login_tab:

            st.subheader("Welcome Back")

            with st.form("login_form"):

                username = st.text_input("Username")

                password = st.text_input(
                    "Password",
                    type="password"
                )

                submitted = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

            if submitted:

                if not username or not password:

                    st.warning(
                        "Please enter your username and password."
                    )

                else:

                    status, result = api_request(
                        "POST",
                        "/users/login",
                        data={
                            "username": username,
                            "password": password
                        }
                    )

                    if status == 200 and isinstance(result, dict):

                        st.session_state.token = result.get(
                            "access_token"
                        )

                        if not st.session_state.token:

                            st.error(
                                "The API did not return an access token."
                            )

                            return

                        user_status, user_result = api_request(
                            "GET",
                            "/users/me"
                        )

                        if user_status == 200:

                            st.session_state.user = user_result

                            st.success("Login successful!")

                            st.rerun()

                        else:

                            st.session_state.token = None

                            show_api_error(
                                user_status,
                                user_result
                            )

                    else:

                        show_api_error(status, result)

        # ---------------- REGISTRATION ----------------

        with register_tab:

            st.subheader("Create Your Account")

            with st.form("register_form"):

                new_username = st.text_input(
                    "Username",
                    key="register_username"
                )

                email = st.text_input("Email Address")

                new_password = st.text_input(
                    "Password",
                    type="password",
                    key="register_password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                register = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

            if register:

                if not all([
                    new_username,
                    email,
                    new_password,
                    confirm_password
                ]):

                    st.warning("Please complete all fields.")

                elif new_password != confirm_password:

                    st.error("Passwords do not match.")

                elif len(new_password) < 10:

                    st.error(
                        "Password must be at least 10 characters long."
                    )

                else:

                    status, result = api_request(
                        "POST",
                        "/users/register",
                        json={
                            "username": new_username,
                            "email": email,
                            "password": new_password
                        }
                    )

                    if status in (200, 201):

                        st.success(
                            "Account created successfully. Please log in."
                        )

                    else:

                        show_api_error(status, result)


# =========================================================
# AUTHENTICATION CHECK
# =========================================================

if not st.session_state.token:

    login_page()

    st.stop()


# =========================================================
# CURRENT USER
# =========================================================

if not st.session_state.user:

    status, result = api_request(
        "GET",
        "/users/me"
    )

    if status == 200:

        st.session_state.user = result

    else:

        st.session_state.token = None
        st.session_state.user = None

        st.rerun()


user = st.session_state.user

if not isinstance(user, dict):

    st.error("Unable to load user information.")

    st.stop()


role = user.get("role", "viewer")


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

st.sidebar.markdown("# 🔷 ORION AI")

st.sidebar.caption("Enterprise AI Platform")

st.sidebar.markdown("---")

st.sidebar.write(
    f"**User:** {user.get('username', 'User')}"
)

st.sidebar.write(
    f"**Role:** {role.upper()}"
)

st.sidebar.markdown("---")


pages = [
    "Overview",
    "Data Management",
    "Analytics",
    "AI Models",
    "Predictions",
    "Reports",
    "Profile"
]


selected_page = st.sidebar.radio(
    "NAVIGATION",
    pages,
    index=(
        pages.index(st.session_state.page)
        if st.session_state.page in pages
        else 0
    )
)

st.session_state.page = selected_page

st.sidebar.markdown("---")


if st.sidebar.button(
    "Logout",
    use_container_width=True
):

    st.session_state.token = None
    st.session_state.user = None
    st.session_state.last_analysis = None
    st.session_state.last_analysis_dataset = None

    st.rerun()


st.sidebar.caption("ORION AI | Version 1.0")


# =========================================================
# PAGE HEADER
# =========================================================

st.title(f"🔷 {selected_page}")

st.caption(
    "Intelligent Enterprise Data Science & AI Platform"
)


# =========================================================
# OVERVIEW DASHBOARD
# =========================================================

if selected_page == "Overview":

    st.subheader("Platform Overview")

    dataset_status, dataset_result = api_request(
        "GET",
        "/datasets"
    )

    model_status, model_result = api_request(
        "GET",
        "/models"
    )

    datasets = (
        get_list(dataset_result, "datasets")
        if dataset_status == 200
        else []
    )

    models = (
        get_list(model_result, "models")
        if model_status == 200
        else []
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Datasets", len(datasets))

    col2.metric("AI Models", len(models))

    col3.metric("User Role", role.upper())

    col4.metric(
        "API Status",
        "Connected" if dataset_status == 200 else "Check API"
    )

    st.markdown("---")

    st.subheader("System Status")

    health_status, health_result = api_request(
        "GET",
        "/health"
    )

    a, b, c = st.columns(3)

    a.success("Frontend Running")

    if health_status == 200:

        b.success("Backend Connected")

    else:

        b.error("Backend Disconnected")

    if dataset_status == 200:

        c.success("Database/API Accessible")

    else:

        c.warning("Database/API Check Required")

    st.markdown("---")

    st.subheader("Recent Datasets")

    if dataset_status == 200:

        display_table(datasets[:5])

    else:

        show_api_error(
            dataset_status,
            dataset_result
        )

    st.subheader("Available AI Models")

    if model_status == 200:

        display_table(models[:5])

    else:

        show_api_error(
            model_status,
            model_result
        )


# =========================================================
# DATA MANAGEMENT
# =========================================================

elif selected_page == "Data Management":

    st.subheader("Upload Dataset")

    if role not in ["analyst", "admin"]:

        st.warning(
            "Analyst or Admin role is required to upload datasets."
        )

    else:

        uploaded_file = st.file_uploader(
            "Select a CSV Dataset",
            type=["csv"]
        )

        if uploaded_file:

            st.write(
                "Selected file:",
                uploaded_file.name
            )

            if st.button("Upload Dataset"):

                status, result = api_request(
                    "POST",
                    "/datasets/upload",
                    files={
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            "text/csv"
                        )
                    }
                )

                if status in (200, 201):

                    st.success(
                        "Dataset uploaded successfully!"
                    )

                    st.json(result)

                else:

                    show_api_error(status, result)

    st.markdown("---")

    st.subheader("Available Datasets")

    status, result = api_request(
        "GET",
        "/datasets"
    )

    if status == 200:

        datasets = get_list(result, "datasets")

        display_table(datasets)

    else:

        show_api_error(status, result)


# =========================================================
# ANALYTICS
# =========================================================

elif selected_page == "Analytics":

    st.subheader("Exploratory Data Analysis")

    if role not in ["analyst", "admin"]:

        st.warning(
            "Analyst or Admin role is required to access analytics."
        )

    else:

        status, result = api_request(
            "GET",
            "/datasets"
        )

        if status != 200:

            show_api_error(status, result)

        else:

            datasets = get_list(result, "datasets")

            if not datasets:

                st.info(
                    "Please upload a CSV file in Data Management first."
                )

            else:

                dataset_options = {
                    get_dataset_name(item): get_dataset_id(item)
                    for item in datasets
                    if get_dataset_id(item) is not None
                }

                if dataset_options:

                    selected_name = st.selectbox(
                        "Select Dataset",
                        list(dataset_options.keys())
                    )

                    selected_id = dataset_options[selected_name]

                    if st.button("Run EDA"):

                        analysis_status, analysis_result = api_request(
                            "GET",
                            f"/datasets/{selected_id}/analysis"
                        )

                        if analysis_status == 200:

                            st.session_state.last_analysis = analysis_result

                            st.session_state.last_analysis_dataset = (
                                selected_name
                            )

                            st.success("Analysis completed!")

                        else:

                            show_api_error(
                                analysis_status,
                                analysis_result
                            )

                else:

                    st.warning(
                        "The dataset response does not contain a dataset ID."
                    )

    if st.session_state.last_analysis is not None:

        st.markdown("---")

        st.subheader("Analysis Results")

        st.json(st.session_state.last_analysis)


# =========================================================
# AI MODELS
# =========================================================

elif selected_page == "AI Models":

    st.subheader("Train Machine Learning Model")

    if role not in ["analyst", "admin"]:

        st.warning(
            "Analyst or Admin role is required to train models."
        )

    else:

        dataset_status, dataset_result = api_request(
            "GET",
            "/datasets"
        )

        if dataset_status == 200:

            datasets = get_list(
                dataset_result,
                "datasets"
            )

            dataset_options = {
                get_dataset_name(item): get_dataset_id(item)
                for item in datasets
                if get_dataset_id(item) is not None
            }

            if not dataset_options:

                st.info(
                    "Please upload a dataset before training a model."
                )

            else:

                with st.form("training_form"):

                    selected_dataset_name = st.selectbox(
                        "Training Dataset",
                        list(dataset_options.keys())
                    )

                    target_column = st.text_input(
                        "Target Column"
                    )

                    task_type = st.selectbox(
                        "Task Type",
                        [
                            "classification",
                            "regression"
                        ]
                    )

                    model_name = st.text_input(
                        "Model Name (Optional)"
                    )

                    train_button = st.form_submit_button(
                        "Train Model"
                    )

                if train_button:

                    if not target_column.strip():

                        st.warning(
                            "Please enter the target column."
                        )

                    else:

                        payload = {
                            "dataset_id": dataset_options[
                                selected_dataset_name
                            ],
                            "target_column": target_column.strip(),
                            "task_type": task_type,
                            "model_name": model_name.strip() or None
                        }

                        status, result = api_request(
                            "POST",
                            "/models/train",
                            json=payload
                        )

                        if status in (200, 201):

                            st.success(
                                "Model training completed successfully!"
                            )

                            st.json(result)

                        else:

                            show_api_error(status, result)

        else:

            show_api_error(
                dataset_status,
                dataset_result
            )

    st.markdown("---")

    st.subheader("Trained Models")

    model_status, model_result = api_request(
        "GET",
        "/models"
    )

    if model_status == 200:

        models = get_list(
            model_result,
            "models"
        )

        display_table(models)

        if role == "admin" and models:

            model_options = {
                get_model_name(item): get_model_id(item)
                for item in models
                if get_model_id(item) is not None
            }

            if model_options:

                selected_model_name = st.selectbox(
                    "Select Model to Delete",
                    list(model_options.keys())
                )

                if st.button("Delete Selected Model"):

                    delete_status, delete_result = api_request(
                        "DELETE",
                        f"/models/{model_options[selected_model_name]}"
                    )

                    if delete_status in (200, 204):

                        st.success("Model deleted.")

                        st.rerun()

                    else:

                        show_api_error(
                            delete_status,
                            delete_result
                        )

    else:

        show_api_error(
            model_status,
            model_result
        )


# =========================================================
# PREDICTIONS
# =========================================================

elif selected_page == "Predictions":

    st.subheader("AI Model Predictions")

    if role not in ["analyst", "admin"]:

        st.warning(
            "Analyst or Admin role is required to generate predictions."
        )

    else:

        status, result = api_request(
            "GET",
            "/models"
        )

        if status != 200:

            show_api_error(status, result)

        else:

            models = get_list(result, "models")

            model_options = {
                get_model_name(item): get_model_id(item)
                for item in models
                if get_model_id(item) is not None
            }

            if not model_options:

                st.info(
                    "Please train a model in the AI Models section first."
                )

            else:

                selected_model_name = st.selectbox(
                    "Select Trained Model",
                    list(model_options.keys())
                )

                st.write(
                    "Provide a list of records in JSON format."
                )

                example = (
                    '[{"feature_1": 10, "feature_2": 20}]'
                )

                records_text = st.text_area(
                    "Prediction Input",
                    value=example,
                    height=150
                )

                if st.button("Generate Prediction"):

                    try:

                        records = json.loads(records_text)

                        if not isinstance(records, list) or not records:

                            st.error(
                                "The input JSON must be a non-empty list."
                            )

                        elif not all(
                            isinstance(item, dict)
                            for item in records
                        ):

                            st.error(
                                "Each record in the list must be a JSON object."
                            )

                        else:

                            model_id = model_options[
                                selected_model_name
                            ]

                            prediction_status, prediction_result = (
                                api_request(
                                    "POST",
                                    f"/models/{model_id}/predict",
                                    json={
                                        "records": records
                                    }
                                )
                            )

                            if prediction_status == 200:

                                st.success(
                                    "Predictions generated!"
                                )

                                st.json(prediction_result)

                            else:

                                show_api_error(
                                    prediction_status,
                                    prediction_result
                                )

                    except json.JSONDecodeError:

                        st.error(
                            "Please enter valid JSON."
                        )


# =========================================================
# REPORTS
# =========================================================

elif selected_page == "Reports":

    st.subheader("Reports & Export")

    if st.session_state.last_analysis is not None:

        st.write(
            "Latest analysis:",
            st.session_state.last_analysis_dataset
        )

        analysis = st.session_state.last_analysis

        if isinstance(analysis, dict):

            report_rows = []

            for key, value in analysis.items():

                if isinstance(value, (dict, list)):

                    value = json.dumps(
                        value,
                        default=str
                    )

                report_rows.append({
                    "Metric": key,
                    "Value": value
                })

            report_df = pd.DataFrame(report_rows)

            st.dataframe(
                report_df,
                use_container_width=True
            )

            csv_data = report_df.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                "Download Analysis Report (CSV)",
                data=csv_data,
                file_name="orion_ai_analysis_report.csv",
                mime="text/csv"
            )

        elif isinstance(analysis, list):

            report_df = pd.json_normalize(analysis)

            st.dataframe(
                report_df,
                use_container_width=True
            )

            st.download_button(
                "Download Report (CSV)",
                data=report_df.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="orion_ai_report.csv",
                mime="text/csv"
            )

        else:

            st.write(analysis)

    else:

        st.info(
            "Run EDA in the Analytics section before generating a report."
        )


# =========================================================
# USER PROFILE
# =========================================================

elif selected_page == "Profile":

    st.subheader("User Profile")

    st.write(
        "**Username:**",
        user.get("username", "N/A")
    )

    st.write(
        "**Email:**",
        user.get("email", "N/A")
    )

    st.write(
        "**Role:**",
        user.get("role", "N/A")
    )

    st.write(
        "**Account Active:**",
        user.get("is_active", "N/A")
    )

    st.markdown("---")

    st.subheader("Account Permissions")

    if role == "admin":

        st.success(
            "Admin: Full administrative permissions."
        )

    elif role == "analyst":

        st.info(
            "Analyst: Dataset analysis, model training and predictions."
        )

    else:

        st.info(
            "Viewer: Read-only access to available resources."
        )


# =========================================================
# FOOTER
# =========================================================

st.markdown("---")

st.caption(
    "© ORION AI | Intelligent Enterprise Data Science & AI Platform"
)

