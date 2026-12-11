
import { useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

type User = {
  id: number;
  username: string;
  email: string;
  role: "viewer" | "analyst" | "admin";
  is_active: boolean;
};

type Dataset = {
  dataset_id: string;
  filename: string;
  columns: number;
};

type ColumnDetail = {
  column: string;
  data_type: string;
  missing_values: number;
  missing_percentage: number;
  unique_values: number;
};

type Analysis = {
  dataset_id: string;
  rows: number;
  columns: number;
  numeric_columns: string[];
  categorical_columns: string[];
  missing_values: Record<string, number>;
  column_details: ColumnDetail[];
  statistics: Record<string, Record<string, unknown>>;
  message: string;
};

type AIModel = {
  model_id: string;
  model_name: string;
  algorithm: string;
  dataset_id: string;
  target_column: string;
  task_type: "classification" | "regression";
  feature_columns: string[];
  training_rows: number;
  testing_rows: number;
  total_rows_used: number;
  metrics: Record<string, number>;
  artifact: string;
  created_at: string;
};

type PredictionResult = {
  model_id: string;
  model_name: string;
  task_type: string;
  total_predictions: number;
  predictions: unknown[];
  probabilities?: Record<string, number>[] | null;
};

const menu = [
  "Overview",
  "Data Management",
  "Analytics",
  "AI Models",
  "Reports",
  "Settings",
];

function App() {
  const [token, setToken] = useState(
    () => localStorage.getItem("orion_token") || ""
  );

  const [user, setUser] = useState<User | null>(null);
  const [backendStatus, setBackendStatus] = useState("Checking");
  const [active, setActive] = useState("Overview");
  const [authMode, setAuthMode] = useState<"login" | "register">("login");

  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDataset, setSelectedDataset] = useState("");
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [dataLoading, setDataLoading] = useState(false);
  const [dataError, setDataError] = useState("");

  const [reportLoading, setReportLoading] = useState(false);
  const [reportMessage, setReportMessage] = useState("");
  const [reportError, setReportError] = useState("");
  const [reportsGenerated, setReportsGenerated] = useState(0);

  // ======================================
  // AI MODEL STATES
  // ======================================

  const [models, setModels] = useState<AIModel[]>([]);
  const [modelsLoading, setModelsLoading] = useState(false);
  const [modelsError, setModelsError] = useState("");

  const [trainingDataset, setTrainingDataset] = useState("");
  const [trainingColumns, setTrainingColumns] = useState<string[]>([]);
  const [targetColumn, setTargetColumn] = useState("");
  const [taskType, setTaskType] = useState<
    "classification" | "regression"
  >("classification");
  const [modelName, setModelName] = useState("");

  const [trainingLoading, setTrainingLoading] = useState(false);
  const [trainingMessage, setTrainingMessage] = useState("");
  const [trainingError, setTrainingError] = useState("");

  const [selectedModel, setSelectedModel] = useState("");
  const [predictionInput, setPredictionInput] = useState("");
  const [predictionLoading, setPredictionLoading] = useState(false);
  const [predictionError, setPredictionError] = useState("");
  const [predictionResult, setPredictionResult] =
    useState<PredictionResult | null>(null);

  const [deleteLoading, setDeleteLoading] = useState("");

  // ======================================
  // BACKEND CONNECTION
  // ======================================

  useEffect(() => {
    fetch(`${API}/health`)
      .then((response) => {
        if (!response.ok) throw new Error("Backend unavailable");
        return response.json();
      })
      .then((data) => {
        setBackendStatus(
          data.status === "healthy" ? "Connected" : "Error"
        );
      })
      .catch(() => setBackendStatus("Offline"));
  }, []);

  // ======================================
  // AUTHENTICATION
  // ======================================

  useEffect(() => {
    if (!token) {
      setUser(null);
      return;
    }

    fetch(`${API}/users/me`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    })
      .then(async (response) => {
        if (!response.ok) throw new Error("Session expired");
        return response.json();
      })
      .then((data: User) => {
        setUser(data);
        setMessage("");
      })
      .catch(() => {
        localStorage.removeItem("orion_token");
        setToken("");
        setUser(null);
      });
  }, [token]);

  useEffect(() => {
    if (!token || !user) return;
    loadDatasets();
  }, [token, user]);

  // Load models when AI Models page opens.
  useEffect(() => {
    if (token && user && active === "AI Models") {
      loadModels();
    }
  }, [token, user, active]);

  // ======================================
  // DATASET FUNCTIONS
  // ======================================

  async function loadDatasets() {
    setDataLoading(true);
    setDataError("");

    try {
      const response = await fetch(`${API}/datasets`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not load datasets");
      }

      setDatasets(data.datasets || []);
    } catch (error) {
      setDataError(
        error instanceof Error ? error.message : "Dataset loading failed"
      );
    } finally {
      setDataLoading(false);
    }
  }

  async function runAnalysis(datasetId: string) {
    if (!datasetId) return;

    setSelectedDataset(datasetId);
    setAnalysis(null);
    setDataError("");
    setDataLoading(true);

    try {
      const response = await fetch(
        `${API}/datasets/${encodeURIComponent(datasetId)}/analysis`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Analysis failed");
      }

      setAnalysis(data);
    } catch (error) {
      setDataError(
        error instanceof Error ? error.message : "Analysis failed"
      );
    } finally {
      setDataLoading(false);
    }
  }

  // ======================================
  // REPORT GENERATION
  // ======================================

  async function generateReport(datasetId: string) {
    if (!datasetId) return;

    setReportLoading(true);
    setReportMessage("");
    setReportError("");

    try {
      const response = await fetch(
        `${API}/datasets/${encodeURIComponent(datasetId)}/analysis`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      const data: Analysis & { detail?: string } =
        await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Report generation failed");
      }

      setAnalysis(data);
      setSelectedDataset(datasetId);

      const rows: string[][] = [
        ["ORION AI - DATA ANALYSIS REPORT"],
        ["Dataset ID", data.dataset_id],
        ["Total Rows", String(data.rows)],
        ["Total Columns", String(data.columns)],
        ["Numeric Columns", data.numeric_columns.join(", ")],
        ["Categorical Columns", data.categorical_columns.join(", ")],
        [],
        ["COLUMN ANALYSIS"],
        [
          "Column",
          "Data Type",
          "Missing Values",
          "Missing %",
          "Unique Values",
        ],
      ];

      data.column_details.forEach((column) => {
        rows.push([
          column.column,
          column.data_type,
          String(column.missing_values),
          `${column.missing_percentage}%`,
          String(column.unique_values),
        ]);
      });

      rows.push(
        [],
        ["MISSING VALUES"],
        ["Column", "Missing Count"]
      );

      Object.entries(data.missing_values).forEach(([column, count]) => {
        rows.push([column, String(count)]);
      });

      rows.push(
        [],
        ["DESCRIPTIVE STATISTICS"],
        ["Statistic", ...Object.keys(data.statistics)]
      );

      const statistics = Array.from(
        new Set(
          Object.values(data.statistics).flatMap((stats) =>
            Object.keys(stats)
          )
        )
      );

      statistics.forEach((statistic) => {
        rows.push([
          statistic,
          ...Object.keys(data.statistics).map((column) =>
            String(data.statistics[column]?.[statistic] ?? "")
          ),
        ]);
      });

      const csv = rows
        .map((row) =>
          row
            .map(
              (value) =>
                `"${String(value ?? "").replace(/"/g, '""')}"`
            )
            .join(",")
        )
        .join("\r\n");

      const blob = new Blob(["\uFEFF" + csv], {
        type: "text/csv;charset=utf-8;",
      });

      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = url;
      link.download = `ORION_AI_Report_${datasetId}.csv`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      URL.revokeObjectURL(url);

      setReportsGenerated((previous) => previous + 1);
      setReportMessage(
        "Report generated and downloaded successfully!"
      );
    } catch (error) {
      setReportError(
        error instanceof Error
          ? error.message
          : "Report generation failed"
      );
    } finally {
      setReportLoading(false);
    }
  }

  // ======================================
  // AI MODEL FUNCTIONS
  // ======================================

  async function loadModels() {
    setModelsLoading(true);
    setModelsError("");

    try {
      const response = await fetch(`${API}/models`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not load models");
      }

      setModels(data.models || []);
    } catch (error) {
      setModelsError(
        error instanceof Error ? error.message : "Model loading failed"
      );
    } finally {
      setModelsLoading(false);
    }
  }

  async function loadTrainingColumns(datasetId: string) {
    setTrainingDataset(datasetId);
    setTrainingColumns([]);
    setTargetColumn("");
    setTrainingError("");
    setTrainingMessage("");

    if (!datasetId) return;

    try {
      const response = await fetch(
        `${API}/datasets/${encodeURIComponent(datasetId)}/analysis`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not load dataset columns");
      }

      const columns: string[] = (data.column_details || []).map(
        (item: ColumnDetail) => item.column
      );

      setTrainingColumns(columns);
    } catch (error) {
      setTrainingError(
        error instanceof Error
          ? error.message
          : "Could not load target columns"
      );
    }
  }

  async function trainAIModel(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!trainingDataset || !targetColumn) {
      setTrainingError("Please select a dataset and target column.");
      return;
    }

    setTrainingLoading(true);
    setTrainingError("");
    setTrainingMessage("");

    try {
      const response = await fetch(`${API}/models/train`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          dataset_id: trainingDataset,
          target_column: targetColumn,
          task_type: taskType,
          model_name: modelName.trim() || null,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : JSON.stringify(data.detail || "Model training failed")
        );
      }

      setTrainingMessage(
        `Model "${data.model_name}" trained and saved successfully!`
      );

      setModelName("");
      setSelectedModel(data.model_id);

      await loadModels();
    } catch (error) {
      setTrainingError(
        error instanceof Error ? error.message : "Model training failed"
      );
    } finally {
      setTrainingLoading(false);
    }
  }

  async function removeAIModel(modelId: string) {
    const confirmed = window.confirm(
      "Are you sure you want to delete this trained model?"
    );

    if (!confirmed) return;

    setDeleteLoading(modelId);
    setModelsError("");

    try {
      const response = await fetch(
        `${API}/models/${encodeURIComponent(modelId)}`,
        {
          method: "DELETE",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Model deletion failed");
      }

      setModels((previous) =>
        previous.filter((model) => model.model_id !== modelId)
      );

      if (selectedModel === modelId) {
        setSelectedModel("");
        setPredictionResult(null);
      }
    } catch (error) {
      setModelsError(
        error instanceof Error ? error.message : "Model deletion failed"
      );
    } finally {
      setDeleteLoading("");
    }
  }

  async function runPrediction(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!selectedModel) {
      setPredictionError("Please select a trained model.");
      return;
    }

    setPredictionLoading(true);
    setPredictionError("");
    setPredictionResult(null);

    try {
      let records: unknown;

      try {
        records = JSON.parse(predictionInput);
      } catch {
        throw new Error("Invalid JSON. Please check your input.");
      }

      if (
        !Array.isArray(records) ||
        records.length === 0 ||
        !records.every(
          (record) =>
            record !== null &&
            typeof record === "object" &&
            !Array.isArray(record)
        )
      ) {
        throw new Error(
          "Enter a non-empty JSON array of feature records."
        );
      }

      const response = await fetch(
        `${API}/models/${encodeURIComponent(selectedModel)}/predict`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ records }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : JSON.stringify(data.detail || "Prediction failed")
        );
      }

      setPredictionResult(data);
    } catch (error) {
      setPredictionError(
        error instanceof Error ? error.message : "Prediction failed"
      );
    } finally {
      setPredictionLoading(false);
    }
  }

  // ======================================
  // AUTH HANDLER
  // ======================================

  async function handleAuth(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setMessage("");

    try {
      if (authMode === "register") {
        const response = await fetch(`${API}/users/register`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            username,
            email,
            password,
          }),
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            typeof data.detail === "string"
              ? data.detail
              : "Registration failed"
          );
        }

        setMessage("Account created! Please log in.");
        setAuthMode("login");
        setPassword("");
      } else {
        const formData = new URLSearchParams();
        formData.append("username", username);
        formData.append("password", password);

        const response = await fetch(`${API}/users/login`, {
          method: "POST",
          headers: {
            "Content-Type": "application/x-www-form-urlencoded",
          },
          body: formData.toString(),
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            typeof data.detail === "string"
              ? data.detail
              : "Login failed"
          );
        }

        localStorage.setItem("orion_token", data.access_token);
        setToken(data.access_token);
        setPassword("");
      }
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Something went wrong"
      );
    } finally {
      setLoading(false);
    }
  }

  // ======================================
  // LOGOUT
  // ======================================

  function logout() {
    localStorage.removeItem("orion_token");
    setToken("");
    setUser(null);
    setUsername("");
    setPassword("");
    setEmail("");
    setActive("Overview");
    setAnalysis(null);
    setDatasets([]);
    setModels([]);
    setPredictionResult(null);
    setMessage("You have logged out successfully.");
  }

  // ======================================
  // AUTH SCREEN
  // ======================================

  if (!token || !user) {
    return (
      <div className="app auth-screen">
        <div className="auth-card">
          <div className="brand auth-brand">
            <div className="brand-icon">O</div>
            <div>
              <h2>ORION AI</h2>
              <span>INTELLIGENCE PLATFORM</span>
            </div>
          </div>

          <h1>
            {authMode === "login" ? "Welcome Back" : "Create Account"}
          </h1>

          <p className="subtitle">
            {authMode === "login"
              ? "Sign in to access your intelligence workspace."
              : "Register to get started with ORION AI."}
          </p>

          <form onSubmit={handleAuth} className="auth-form">
            <label>Username</label>
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter username"
              required
              autoComplete="username"
            />

            {authMode === "register" && (
              <>
                <label>Email</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="Enter email address"
                  required
                  autoComplete="email"
                />
              </>
            )}

            <label>Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              required
              autoComplete={
                authMode === "login"
                  ? "current-password"
                  : "new-password"
              }
            />

            <button className="auth-submit" disabled={loading}>
              {loading
                ? "Please wait..."
                : authMode === "login"
                  ? "Sign In"
                  : "Create Account"}
            </button>
          </form>

          {message && <p className="auth-message">{message}</p>}

          <p className="auth-switch">
            {authMode === "login"
              ? "Don't have an account? "
              : "Already have an account? "}
            <button
              type="button"
              onClick={() => {
                setMessage("");
                setAuthMode(
                  authMode === "login" ? "register" : "login"
                );
              }}
            >
              {authMode === "login" ? "Register" : "Sign In"}
            </button>
          </p>

          <p className="auth-status">
            Backend API: <strong>{backendStatus}</strong>
          </p>
        </div>
      </div>
    );
  }

  // ======================================
  // MAIN DASHBOARD
  // ======================================

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">O</div>
          <div>
            <h2>ORION AI</h2>
            <span>INTELLIGENCE PLATFORM</span>
          </div>
        </div>

        <p className="menu-label">WORKSPACE</p>

        <nav>
          {menu.map((item, index) => (
            <button
              key={item}
              className={`nav-item ${active === item ? "active" : ""}`}
              onClick={() => setActive(item)}
            >
              <span>{["◫", "▤", "▥", "◈", "▧", "⚙"][index]}</span>
              {item}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="user-avatar">
            {user.username.charAt(0).toUpperCase()}
          </div>
          <div>
            <strong>{user.username}</strong>
            <span>{user.role}</span>
          </div>
          <button className="logout-button" onClick={logout}>
            Logout
          </button>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Workspace / </span>
            <strong>{active}</strong>
          </div>

          <div className="top-right">
            <span className="status-dot"></span>
            System Online
            <div className="profile">
              {user.username.charAt(0).toUpperCase()}
            </div>
          </div>
        </header>

        <section className="content">
          <div className="welcome">
            <div>
              <p className="eyebrow">
                INTELLIGENT ENTERPRISE PLATFORM
              </p>
              <h1>
                {active === "Overview"
                  ? `Welcome, ${user.username}`
                  : active}
              </h1>
              <p className="subtitle">
                Your unified workspace for data science and artificial
                intelligence.
              </p>
            </div>

            <div className="date-chip">● Platform Dashboard</div>
          </div>

          {/* ================================= */}
          {/* OVERVIEW */}
          {/* ================================= */}

          {active === "Overview" && (
            <>
              <div className="stats">
                {[
                  [
                    "Datasets",
                    String(datasets.length).padStart(2, "0"),
                    "Available datasets",
                    "▤",
                  ],
                  [
                    "AI Models",
                    String(models.length).padStart(2, "0"),
                    "Registered models",
                    "◈",
                  ],
                  [
                    "Analyses",
                    analysis ? "01" : "00",
                    "Completed in this session",
                    "▥",
                  ],
                  [
                    "Reports",
                    String(reportsGenerated).padStart(2, "0"),
                    "Generated in this session",
                    "▧",
                  ],
                ].map(([title, value, description, icon]) => (
                  <div className="stat-card" key={title}>
                    <div className="stat-top">
                      <span>{title}</span>
                      <span className="stat-icon">{icon}</span>
                    </div>
                    <h2>{value}</h2>
                    <p>{description}</p>
                  </div>
                ))}
              </div>

              <div className="section-grid">
                <section className="panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Quick Access</h3>
                      <p>Start working with your data</p>
                    </div>
                  </div>

                  <div className="quick-grid">
                    {[
                      ["＋", "Manage Data", "Data Management", "Explore datasets"],
                      ["▥", "Run Analytics", "Analytics", "Analyze your data"],
                      ["◈", "AI Models", "AI Models", "Manage AI models"],
                      ["▧", "View Reports", "Reports", "Review reports"],
                    ].map(([icon, title, page, description]) => (
                      <button
                        className="quick-card"
                        key={page}
                        onClick={() => setActive(page)}
                      >
                        <span className="quick-icon">{icon}</span>
                        <strong>{title}</strong>
                        <small>{description}</small>
                      </button>
                    ))}
                  </div>
                </section>

                <section className="panel system-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Platform Status</h3>
                      <p>System overview</p>
                    </div>
                    <span className="online-badge">Operational</span>
                  </div>

                  <div className="system-row">
                    <span>Frontend</span>
                    <strong className="good">● Running</strong>
                  </div>
                  <div className="system-row">
                    <span>Backend API</span>
                    <strong
                      className={
                        backendStatus === "Connected"
                          ? "good"
                          : "pending"
                      }
                    >
                      ● {backendStatus}
                    </strong>
                  </div>
                  <div className="system-row">
                    <span>Database</span>
                    <strong className="good">● Configured</strong>
                  </div>
                  <div className="system-row">
                    <span>Signed in as</span>
                    <strong>{user.role}</strong>
                  </div>
                </section>
              </div>

              <section className="panel activity">
                <div className="panel-heading">
                  <div>
                    <h3>Account Information</h3>
                    <p>Your authenticated profile</p>
                  </div>
                </div>

                <div className="system-row">
                  <span>Username</span>
                  <strong>{user.username}</strong>
                </div>
                <div className="system-row">
                  <span>Email</span>
                  <strong>{user.email}</strong>
                </div>
                <div className="system-row">
                  <span>Account role</span>
                  <strong>{user.role}</strong>
                </div>
                <div className="system-row">
                  <span>Account status</span>
                  <strong className={user.is_active ? "good" : "pending"}>
                    {user.is_active ? "Active" : "Inactive"}
                  </strong>
                </div>
              </section>
            </>
          )}

          {/* ================================= */}
          {/* DATA MANAGEMENT */}
          {/* ================================= */}

          {active === "Data Management" && (
            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h3>Dataset Management</h3>
                  <p>View datasets stored in ORION AI</p>
                </div>
                <button onClick={loadDatasets} disabled={dataLoading}>
                  {dataLoading ? "Loading..." : "Refresh"}
                </button>
              </div>

              {dataError && <p className="auth-message">{dataError}</p>}

              {datasets.length === 0 ? (
                <p>
                  No datasets available. Upload a CSV dataset through the
                  API to get started.
                </p>
              ) : (
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Dataset ID</th>
                        <th>Stored File</th>
                        <th>Columns</th>
                        <th>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {datasets.map((dataset) => (
                        <tr key={dataset.dataset_id}>
                          <td>{dataset.dataset_id}</td>
                          <td>{dataset.filename}</td>
                          <td>{dataset.columns}</td>
                          <td>
                            <button
                              onClick={() => {
                                setActive("Analytics");
                                runAnalysis(dataset.dataset_id);
                              }}
                            >
                              Analyze
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          )}

          {/* ================================= */}
          {/* ANALYTICS */}
          {/* ================================= */}

          {active === "Analytics" && (
            <>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Exploratory Data Analysis</h3>
                    <p>
                      Generate dataset statistics and column insights
                    </p>
                  </div>
                  <button onClick={loadDatasets} disabled={dataLoading}>
                    Refresh Datasets
                  </button>
                </div>

                <label htmlFor="dataset-select">Select Dataset</label>
                <select
                  id="dataset-select"
                  value={selectedDataset}
                  onChange={(event) =>
                    setSelectedDataset(event.target.value)
                  }
                >
                  <option value="">Choose a dataset</option>
                  {datasets.map((dataset) => (
                    <option
                      key={dataset.dataset_id}
                      value={dataset.dataset_id}
                    >
                      {dataset.filename}
                    </option>
                  ))}
                </select>

                <button
                  onClick={() => runAnalysis(selectedDataset)}
                  disabled={!selectedDataset || dataLoading}
                >
                  {dataLoading ? "Analyzing..." : "Run Data Analysis"}
                </button>

                {dataError && <p className="auth-message">{dataError}</p>}
              </section>

              {analysis && (
                <>
                  <div className="stats">
                    {[
                      ["Rows", analysis.rows, "Total records"],
                      ["Columns", analysis.columns, "Total features"],
                      [
                        "Numeric",
                        analysis.numeric_columns.length,
                        "Numeric features",
                      ],
                      [
                        "Categorical",
                        analysis.categorical_columns.length,
                        "Categorical features",
                      ],
                    ].map(([title, value, description]) => (
                      <div className="stat-card" key={String(title)}>
                        <div className="stat-top">
                          <span>{title}</span>
                        </div>
                        <h2>{value}</h2>
                        <p>{description}</p>
                      </div>
                    ))}
                  </div>

                  <section className="panel">
                    <div className="panel-heading">
                      <div>
                        <h3>Column Analysis</h3>
                        <p>
                          Data types, missing values and unique values
                        </p>
                      </div>
                    </div>

                    <div className="table-wrap">
                      <table>
                        <thead>
                          <tr>
                            <th>Column</th>
                            <th>Data Type</th>
                            <th>Missing</th>
                            <th>Missing %</th>
                            <th>Unique Values</th>
                          </tr>
                        </thead>
                        <tbody>
                          {analysis.column_details.map((column) => (
                            <tr key={column.column}>
                              <td>{column.column}</td>
                              <td>{column.data_type}</td>
                              <td>{column.missing_values}</td>
                              <td>{column.missing_percentage}%</td>
                              <td>{column.unique_values}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </section>

                  <section className="panel">
                    <h3>Missing Values</h3>
                    {Object.entries(analysis.missing_values).map(
                      ([name, count]) => (
                        <div className="system-row" key={name}>
                          <span>{name}</span>
                          <strong>{count}</strong>
                        </div>
                      )
                    )}
                  </section>

                  <section className="panel">
                    <h3>Descriptive Statistics</h3>
                    <div className="table-wrap">
                      <table>
                        <thead>
                          <tr>
                            <th>Statistic</th>
                            {Object.keys(analysis.statistics).map(
                              (column) => (
                                <th key={column}>{column}</th>
                              )
                            )}
                          </tr>
                        </thead>
                        <tbody>
                          {Array.from(
                            new Set(
                              Object.values(analysis.statistics).flatMap(
                                (stats) => Object.keys(stats)
                              )
                            )
                          ).map((statistic) => (
                            <tr key={statistic}>
                              <td>{statistic}</td>
                              {Object.keys(analysis.statistics).map(
                                (column) => (
                                  <td key={column}>
                                    {String(
                                      analysis.statistics[column]?.[
                                        statistic
                                      ] ?? "-"
                                    )}
                                  </td>
                                )
                              )}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </section>
                </>
              )}
            </>
          )}

          {/* ================================= */}
          {/* AI MODELS */}
          {/* ================================= */}

          {active === "AI Models" && (
            <>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Machine Learning Workspace</h3>
                    <p>
                      Train, manage and use your machine learning models
                    </p>
                  </div>

                  <button
                    onClick={loadModels}
                    disabled={modelsLoading}
                  >
                    {modelsLoading ? "Loading..." : "Refresh Models"}
                  </button>
                </div>

                <div className="stats">
                  <div className="stat-card">
                    <div className="stat-top">
                      <span>Total Models</span>
                    </div>
                    <h2>{models.length}</h2>
                    <p>Saved trained models</p>
                  </div>

                  <div className="stat-card">
                    <div className="stat-top">
                      <span>Classification</span>
                    </div>
                    <h2>
                      {
                        models.filter(
                          (model) => model.task_type === "classification"
                        ).length
                      }
                    </h2>
                    <p>Classification models</p>
                  </div>

                  <div className="stat-card">
                    <div className="stat-top">
                      <span>Regression</span>
                    </div>
                    <h2>
                      {
                        models.filter(
                          (model) => model.task_type === "regression"
                        ).length
                      }
                    </h2>
                    <p>Regression models</p>
                  </div>
                </div>

                {modelsError && (
                  <p className="auth-message">{modelsError}</p>
                )}
              </section>

              {/* MODEL TRAINING */}

              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Train New Model</h3>
                    <p>
                      Create a Random Forest classification or regression
                      model
                    </p>
                  </div>
                  <span className="online-badge">Training Available</span>
                </div>

                {user.role === "viewer" ? (
                  <p>
                    Model training requires Analyst or Admin access.
                  </p>
                ) : (
                  <form
                    className="auth-form"
                    onSubmit={trainAIModel}
                  >
                    <label htmlFor="training-dataset">
                      Training Dataset
                    </label>

                    <select
                      id="training-dataset"
                      value={trainingDataset}
                      onChange={(event) =>
                        loadTrainingColumns(event.target.value)
                      }
                      required
                    >
                      <option value="">Select a dataset</option>
                      {datasets.map((dataset) => (
                        <option
                          key={dataset.dataset_id}
                          value={dataset.dataset_id}
                        >
                          {dataset.filename}
                        </option>
                      ))}
                    </select>

                    <label htmlFor="target-column">
                      Target Column
                    </label>

                    <select
                      id="target-column"
                      value={targetColumn}
                      onChange={(event) =>
                        setTargetColumn(event.target.value)
                      }
                      required
                      disabled={trainingColumns.length === 0}
                    >
                      <option value="">Select target column</option>
                      {trainingColumns.map((column) => (
                        <option key={column} value={column}>
                          {column}
                        </option>
                      ))}
                    </select>

                    <label htmlFor="task-type">Machine Learning Task</label>

                    <select
                      id="task-type"
                      value={taskType}
                      onChange={(event) =>
                        setTaskType(
                          event.target.value as
                            | "classification"
                            | "regression"
                        )
                      }
                    >
                      <option value="classification">
                        Classification
                      </option>
                      <option value="regression">Regression</option>
                    </select>

                    <label htmlFor="model-name">
                      Model Name (Optional)
                    </label>

                    <input
                      id="model-name"
                      value={modelName}
                      onChange={(event) =>
                        setModelName(event.target.value)
                      }
                      placeholder="e.g. ORION Customer Prediction"
                    />

                    <button
                      type="submit"
                      disabled={
                        trainingLoading ||
                        !trainingDataset ||
                        !targetColumn
                      }
                    >
                      {trainingLoading
                        ? "Training Model..."
                        : "Train Machine Learning Model"}
                    </button>
                  </form>
                )}

                {trainingMessage && (
                  <p className="good">{trainingMessage}</p>
                )}

                {trainingError && (
                  <p className="auth-message">{trainingError}</p>
                )}

                {datasets.length === 0 && (
                  <p>Upload a dataset before training a model.</p>
                )}
              </section>

              {/* SAVED MODELS */}

              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Saved Models</h3>
                    <p>
                      View model information and evaluation results
                    </p>
                  </div>
                  <span className="online-badge">
                    {models.length} Models
                  </span>
                </div>

                {modelsLoading ? (
                  <p>Loading saved models...</p>
                ) : models.length === 0 ? (
                  <p>
                    No trained models available. Train your first model
                    above.
                  </p>
                ) : (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Model</th>
                          <th>Algorithm</th>
                          <th>Task</th>
                          <th>Target</th>
                          <th>Training Rows</th>
                          <th>Metrics</th>
                          <th>Actions</th>
                        </tr>
                      </thead>

                      <tbody>
                        {models.map((model) => (
                          <tr key={model.model_id}>
                            <td>
                              <strong>{model.model_name}</strong>
                              <br />
                              <small>{model.model_id.slice(0, 8)}</small>
                            </td>

                            <td>{model.algorithm}</td>

                            <td>{model.task_type}</td>

                            <td>{model.target_column}</td>

                            <td>{model.training_rows}</td>

                            <td>
                              {Object.entries(model.metrics || {}).map(
                                ([key, value]) => (
                                  <div key={key}>
                                    <small>
                                      {key}: {value}
                                    </small>
                                  </div>
                                )
                              )}
                            </td>

                            <td>
                              <button
                                onClick={() => {
                                  setSelectedModel(model.model_id);
                                  setPredictionResult(null);
                                  setPredictionError("");
                                  setPredictionInput("");
                                }}
                              >
                                Predict
                              </button>

                              {user.role === "admin" && (
                                <button
                                  onClick={() =>
                                    removeAIModel(model.model_id)
                                  }
                                  disabled={
                                    deleteLoading === model.model_id
                                  }
                                >
                                  {deleteLoading === model.model_id
                                    ? "Deleting..."
                                    : "Delete"}
                                </button>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>

              {/* MODEL DETAILS */}

              {selectedModel && (
                <section className="panel">
                  <h3>Prediction Workspace</h3>

                  <p>
                    Selected Model:{" "}
                    <strong>
                      {models.find(
                        (model) => model.model_id === selectedModel
                      )?.model_name || selectedModel}
                    </strong>
                  </p>

                  <p>
                    Required feature columns:
                  </p>

                  <div className="system-row">
                    <span>
                      {models
                        .find(
                          (model) => model.model_id === selectedModel
                        )
                        ?.feature_columns.join(", ") || "Loading"}
                    </span>
                  </div>

                  <form
                    className="auth-form"
                    onSubmit={runPrediction}
                  >
                    <label htmlFor="prediction-input">
                      Input Records (JSON Array)
                    </label>

                    <textarea
                      id="prediction-input"
                      rows={9}
                      value={predictionInput}
                      onChange={(event) => {
                        setPredictionInput(event.target.value);
                        setPredictionResult(null);
                      }}
                      placeholder={`[
  {
    "feature_1": 10,
    "feature_2": "example"
  }
]`}
                      required
                    />

                    <p className="subtitle">
                      Use the exact feature names and compatible values
                      expected by the selected model. Do not include the
                      target column.
                    </p>

                    <button
                      type="submit"
                      disabled={predictionLoading}
                    >
                      {predictionLoading
                        ? "Generating Predictions..."
                        : "Generate Predictions"}
                    </button>
                  </form>

                  {predictionError && (
                    <p className="auth-message">{predictionError}</p>
                  )}

                  {predictionResult && (
                    <div>
                      <h3>Prediction Results</h3>

                      <div className="stats">
                        <div className="stat-card">
                          <div className="stat-top">
                            <span>Predictions</span>
                          </div>
                          <h2>
                            {predictionResult.total_predictions}
                          </h2>
                          <p>Generated results</p>
                        </div>

                        <div className="stat-card">
                          <div className="stat-top">
                            <span>Task Type</span>
                          </div>
                          <h2>{predictionResult.task_type}</h2>
                          <p>Model task</p>
                        </div>
                      </div>

                      <h4>Predicted Values</h4>

                      <div className="table-wrap">
                        <table>
                          <thead>
                            <tr>
                              <th>Record</th>
                              <th>Prediction</th>
                            </tr>
                          </thead>

                          <tbody>
                            {predictionResult.predictions.map(
                              (prediction, index) => (
                                <tr key={index}>
                                  <td>{index + 1}</td>
                                  <td>{String(prediction)}</td>
                                </tr>
                              )
                            )}
                          </tbody>
                        </table>
                      </div>

                      {predictionResult.probabilities && (
                        <>
                          <h4>Classification Probabilities</h4>
                          <pre>
                            {JSON.stringify(
                              predictionResult.probabilities,
                              null,
                              2
                            )}
                          </pre>
                        </>
                      )}
                    </div>
                  )}
                </section>
              )}
            </>
          )}

          {/* ================================= */}
          {/* REPORTS */}
          {/* ================================= */}

          {active === "Reports" && (
            <>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Report Generation</h3>
                    <p>
                      Generate downloadable data analysis reports
                    </p>
                  </div>
                  <span className="online-badge">Available</span>
                </div>

                <label htmlFor="report-dataset-select">
                  Select Dataset
                </label>

                <select
                  id="report-dataset-select"
                  value={selectedDataset}
                  onChange={(event) => {
                    setSelectedDataset(event.target.value);
                    setReportMessage("");
                    setReportError("");
                  }}
                >
                  <option value="">Choose a dataset</option>
                  {datasets.map((dataset) => (
                    <option
                      key={dataset.dataset_id}
                      value={dataset.dataset_id}
                    >
                      {dataset.filename}
                    </option>
                  ))}
                </select>

                <button
                  onClick={() => generateReport(selectedDataset)}
                  disabled={!selectedDataset || reportLoading}
                >
                  {reportLoading
                    ? "Generating Report..."
                    : "Generate & Download Report"}
                </button>

                {reportMessage && (
                  <p className="good">{reportMessage}</p>
                )}

                {reportError && (
                  <p className="auth-message">{reportError}</p>
                )}

                {datasets.length === 0 && (
                  <p>
                    No datasets available. Upload a CSV dataset first.
                  </p>
                )}
              </section>

              <div className="stats">
                <div className="stat-card">
                  <div className="stat-top">
                    <span>Available Datasets</span>
                  </div>
                  <h2>{datasets.length}</h2>
                  <p>Stored datasets</p>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <span>Reports Generated</span>
                  </div>
                  <h2>{reportsGenerated}</h2>
                  <p>Generated in this session</p>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <span>Report Format</span>
                  </div>
                  <h2>CSV</h2>
                  <p>Downloadable spreadsheet report</p>
                </div>
              </div>
            </>
          )}

          {/* ================================= */}
          {/* SETTINGS */}
          {/* ================================= */}

          {active === "Settings" && (
            <section className="panel">
              <h3>Settings</h3>
              <p>Account settings</p>

              <div className="system-row">
                <span>Username</span>
                <strong>{user.username}</strong>
              </div>

              <div className="system-row">
                <span>Email</span>
                <strong>{user.email}</strong>
              </div>

              <div className="system-row">
                <span>Role</span>
                <strong>{user.role}</strong>
              </div>
            </section>
          )}

          <footer>
            © 2026 ORION AI · Intelligent Enterprise Data Science
            & AI Platform
          </footer>
        </section>
      </main>
    </div>
  );
}

export default App;
