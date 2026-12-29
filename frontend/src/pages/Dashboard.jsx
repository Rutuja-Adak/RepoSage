
import { useState, useEffect } from "react";
import {
  Folder,
  FolderCode,
  Network,
  MessageSquare,
  Settings,
  UploadCloud,
  Sparkles,
  Code2,
  GitBranch,
  Layers,
  Search, ChevronDown,
    Menu
} from "lucide-react";

import AdvancedSearch from "./AdvancedSearch";
import CodeExplorer from "./CodeExplorer";
import DependencyGraph from "../components/DependencyGraph";
import ImpactAnalyzer from "./ImpactAnalyzer";
import API from "../services/api";
import ArchitectureOverview from "./ArchitectureOverview";
import ChatPanel from "../components/ChatPanel";
import ModuleAnalysis from "./ModuleAnalysis";
import "../styles/Dashboard.css";

function Dashboard() {
  const [activeTab, setActiveTab] = useState("Overview");
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const [chatKey, setChatKey] = useState(0);
  const [selectedFilePath, setSelectedFilePath] = useState("");
const [selectedLineNumber, setSelectedLineNumber] = useState(null);
  const [repositories, setRepositories] = useState([]);
  const [selectedRepositoryId, setSelectedRepositoryId] = useState("");
  const [repositoryLoading, setRepositoryLoading] = useState(false);
const [sidebarOpen, setSidebarOpen] = useState(false);
  const selectedRepository = repositories.find(
    (repo) => repo.id === selectedRepositoryId
  );

  const menuItems = [
    { name: "Overview", icon: FolderCode },
    { name: "Architecture Overview", icon: Folder },
    { name: "Module Analysis", icon: Layers },
    { name: "Advanced Search", icon: Search },
    { name: "Code Explorer", icon: Code2 },
    { name: "Dependency Graph", icon: Network },
    { name: "Change Impact Analyzer", icon: GitBranch },
    { name: "AI Assistant", icon: MessageSquare }
  ];

  // FETCH REPOSITORIES
  const fetchRepositories = async (preferredId = "", preferredName = "") => {
    try {
      setRepositoryLoading(true);

      const response = await API.get("/repositories");
      const repositoryList = response.data.repositories || [];

      setRepositories(repositoryList);

      if (
        preferredId &&
        repositoryList.some((repo) => repo.id === preferredId)
      ) {
        setSelectedRepositoryId(preferredId);
      } else if (
        preferredName &&
        repositoryList.some((repo) => repo.repo_name === preferredName)
      ) {
        const matchingRepo = repositoryList.find(
          (repo) => repo.repo_name === preferredName
        );

        setSelectedRepositoryId(matchingRepo.id);
      } else {
        setSelectedRepositoryId((currentId) => {
          if (repositoryList.some((repo) => repo.id === currentId)) {
            return currentId;
          }

          return repositoryList.length > 0
            ? repositoryList[0].id
            : "";
        });
      }
    } catch (error) {
      console.error("Failed to fetch repositories:", error);
    } finally {
      setRepositoryLoading(false);
    }
  };

  // LOAD REPOSITORIES WHEN DASHBOARD OPENS
  useEffect(() => {
    fetchRepositories();
  }, []);

  // OPEN FILE EVENT
  useEffect(() => {
  const handleOpenFile = (event) => {
    console.log("Original file path:", event.detail.filePath);

    const normalizedPath = event.detail.filePath
      .replace(/\\/g, "/")
      .replace(/^extracted\//, "")
      .replace(/^\/+/, "");

    console.log("Normalized path:", normalizedPath);

    setSelectedFilePath(normalizedPath);
    setSelectedLineNumber(event.detail.lineNumber || null);
    setActiveTab("Code Explorer");
  };

  window.addEventListener("reposage-open-file", handleOpenFile);

  return () => {
    window.removeEventListener("reposage-open-file", handleOpenFile);
  };
}, []);

  // UPLOAD REPOSITORY
  const handleUpload = async (event) => {
    const file = event.target.files[0];

    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".zip")) {
      setUploadMessage("Please select a ZIP file.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      setUploading(true);
      setUploadMessage("");

      const response = await API.post("/upload", formData);

      setUploadMessage(
        `${response.data.message} ${response.data.total_files} Python files found. ${response.data.total_chunks} code chunks processed. ${response.data.stored_chunks} chunks stored in Supabase.`
      );

      const uploadedRepositoryId =
        response.data.repository_id ||
        response.data.repository?.id;

      const uploadedRepositoryName =
        response.data.repository_name ||
        response.data.repo_name ||
        response.data.repository?.repo_name;

      await fetchRepositories(
        uploadedRepositoryId,
        uploadedRepositoryName
      );
setSelectedFilePath("");
setSelectedLineNumber(null);
      setChatKey((prev) => prev + 1);

    } catch (error) {
      console.error("Upload error:", error);

      setUploadMessage(
        error.response?.data?.detail ||
        "Upload failed. Please try again."
      );
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  // RENDER SELECTED PAGE
  const renderContent = () => {
    if (activeTab !== "Overview" && !selectedRepositoryId) {
      return (
        <div className="upload-card">
          <h2>No repository selected</h2>
          <p>Please upload a repository or select one from the sidebar.</p>
        </div>
      );
    }

    if (activeTab === "AI Assistant") {
      return (
        <ChatPanel
          key={`${chatKey}-${selectedRepositoryId}`}
          repositoryId={selectedRepositoryId}
          repositoryName={selectedRepository?.repo_name}
        />
      );
    }

    if (activeTab === "Architecture Overview") {
      return (
        <ArchitectureOverview
  repositoryId={selectedRepositoryId}
  repositoryName={selectedRepository?.repo_name || ""}
/>
      );
    }

    if (activeTab === "Module Analysis") {
      return (
        <ModuleAnalysis
  repositoryId={selectedRepositoryId}
  repositoryName={selectedRepository?.repo_name || ""}
/>
      );
    }

    if (activeTab === "Advanced Search") {
      return (
        <AdvancedSearch
          repositoryId={selectedRepositoryId}
          repositoryName={selectedRepository?.repo_name}
        />
      );
    }

    if (activeTab === "Dependency Graph") {
      return (
        <DependencyGraph
          repositoryId={selectedRepositoryId}
          repositoryName={selectedRepository?.repo_name}
        />
      );
    }

    if (activeTab === "Change Impact Analyzer") {
      return (
        <ImpactAnalyzer
  repositoryId={selectedRepositoryId}
  repositoryName={selectedRepository?.repo_name || ""}
/>
      );
    }

    if (activeTab === "Code Explorer") {
      return (
        <CodeExplorer
          repositoryId={selectedRepositoryId}
  repositoryName={selectedRepository?.repo_name || ""}
  initialFilePath={selectedFilePath}
  initialLineNumber={selectedLineNumber}
        />
      );
    }

    return (
      <>
        <div className="welcome-section">
          <div>
            <span className="eyebrow">
              <Sparkles size={14} />
              CODEBASE INTELLIGENCE
            </span>

            <h1>
              Understand your code.
              <br />
              <span>Build with confidence.</span>
            </h1>

            <p>
              Explore repositories, understand dependencies, and discover how
              your code works with AI.
            </p>
          </div>
        </div>

        <div className="upload-card">
          <div className="upload-icon">
            <UploadCloud size={30} />
          </div>

          <h2>Start with your repository</h2>

          <p>
            Upload a Python project ZIP to explore its architecture and
            understand your codebase.
          </p>

          <input
            type="file"
            accept=".zip"
            id="repository-upload"
            hidden
            onChange={handleUpload}
          />

          <button
            className="upload-button"
            onClick={() =>
              document.getElementById("repository-upload").click()
            }
            disabled={uploading}
          >
            <UploadCloud size={17} />
            {uploading ? "Processing Repository..." : "Upload Repository"}
          </button>

          <small>Supported format: .ZIP</small>

          {uploadMessage && (
            <p className="upload-message">{uploadMessage}</p>
          )}
        </div>

        <div className="section-heading">
          <h2>Explore your codebase</h2>
          <span>AI-powered developer tools</span>
        </div>

       <div className="feature-grid">
  <button
    type="button"
    className="feature-card"
    onClick={() => setActiveTab("Code Explorer")}
  >
    <div className="feature-icon purple">
      <Code2 size={22} />
    </div>
    <h3>Code Explorer</h3>
    <p>Discover functions, classes and source files.</p>
  </button>

  <button
    type="button"
    className="feature-card"
    onClick={() => setActiveTab("Dependency Graph")}
  >
    <div className="feature-icon blue">
      <Network size={22} />
    </div>
    <h3>Dependency Graph</h3>
    <p>Understand how functions connect to each other.</p>
  </button>

  <button
    type="button"
    className="feature-card"
    onClick={() => setActiveTab("Change Impact Analyzer")}
  >
    <div className="feature-icon green">
      <GitBranch size={22} />
    </div>
    <h3>Change Impact Analyzer</h3>
    <p>Identify functions that may be affected by code changes.</p>
  </button>

  <button
    type="button"
    className="feature-card"
    onClick={() => setActiveTab("AI Assistant")}
  >
    <div className="feature-icon green">
      <Sparkles size={22} />
    </div>
    <h3>AI Code Assistant</h3>
    <p>Ask questions and receive source-grounded answers.</p>
  </button>

        </div>
      </>
    );
  };

  return (
    <div className="dashboard">
      {sidebarOpen && (
  <div
    className="sidebar-overlay"
    onClick={() => setSidebarOpen(false)}
  />
)}

<aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-icon">
            <Code2 size={23} />
          </div>

          <span>
            Repo<span className="brand-highlight">Sage</span>
          </span>
        </div>

        <div className="workspace-label">WORKSPACE</div>

       
<div className="repository-card">
  <div className="repository-card-heading">
    <div className="repository-icon">
      <FolderCode size={18} />
    </div>

    <div className="repository-heading-text">
      <strong>Active Repository</strong>
      <span>WORKSPACE</span>
    </div>
  </div>

  <div className="repository-select-wrapper">
    <select
      className="repository-select"
      value={selectedRepositoryId}
      onChange={(e) => {
  setSelectedRepositoryId(e.target.value);
  setSelectedFilePath("");
  setSelectedLineNumber(null);
  setChatKey((prev) => prev + 1);
}}
      disabled={repositoryLoading || repositories.length === 0}
    >
      {repositoryLoading && (
        <option value="">Loading repositories...</option>
      )}

      {!repositoryLoading && repositories.length === 0 && (
        <option value="">No repositories uploaded</option>
      )}

      {repositories.map((repo) => (
        <option key={repo.id} value={repo.id}>
          {repo.repo_name}
        </option>
      ))}
    </select>

    <span className="repository-select-arrow">
      <ChevronDown size={16} />
    </span>
  </div>

  <div className="repository-status">
    <span className="repository-status-dot"></span>
    {repositories.length} repositories available
  </div>
</div>


        <div className="sidebar-label">DEVELOPMENT</div>

        <nav className="sidebar-nav">
          {menuItems.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activeTab === item.name ? "active" : ""
                }`}
                onClick={() => {
  setActiveTab(item.name);
  setSidebarOpen(false);
}}
              >
                <Icon size={18} />
                <span>{item.name}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <button className="nav-item">
            <Settings size={18} />
            <span>Settings</span>
          </button>

          <div className="version">RepoSage v1.0.0</div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <button
  className="mobile-menu-button"
  onClick={() => setSidebarOpen(!sidebarOpen)}
  aria-label="Toggle navigation menu"
>
  <Menu size={23} />
</button>
          <div className="breadcrumb">
            Workspace <span>/</span> {activeTab}
          </div>

          <div className="topbar-right">
            <span className="status">
              <span className="status-dot"></span>
              System Online
            </span>
          </div>
        </header>

        <section className="page-content">
          {renderContent()}
        </section>
      </main>
    </div>
  );
}

export default Dashboard;
