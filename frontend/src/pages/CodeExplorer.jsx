import { useEffect, useRef, useState } from "react";
import {
  FolderCode,
  FileCode2,
  Search,
  Code2,
  ChevronRight,
  Braces,
  Layers,
  LoaderCircle,
  AlertCircle
} from "lucide-react";
import Prism from "prismjs";
import "prismjs/themes/prism-tomorrow.css";
import "prismjs/components/prism-python";
import API from "../services/api";
import "../styles/CodeExplorer.css";

function CodeExplorer({
  repositoryId,
  repositoryName,
  initialFilePath = "",
  initialLineNumber = null
}) {
  const [files, setFiles] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [fileDetails, setFileDetails] = useState(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [loadingFiles, setLoadingFiles] = useState(true);
  const [loadingDetails, setLoadingDetails] = useState(false);
  const [error, setError] = useState("");
  const pendingLineRef = useRef(null);

  // Fetch repository files
  useEffect(() => {
    const fetchFiles = async () => {
      try {
        setLoadingFiles(true);
        setError("");

        if (!repositoryId || !repositoryName) {
  setFiles([]);
  setLoadingFiles(false);
  return;
}

const response = await API.get("/repository/files", {
  params: {
    repository_name: repositoryName
  }
});

setFiles(response.data.files || []);
      } catch (err) {
        setError(
          err.response?.data?.detail ||
          "Unable to load repository files."
        );
      } finally {
        setLoadingFiles(false);
      }
    };

    fetchFiles();
  }, [repositoryId, repositoryName]);
useEffect(() => {
  setSelectedFile(null);
  setFileDetails(null);
  setSearchTerm("");
  setError("");
}, [repositoryId]);
  // Automatically open a file selected from Architecture Overview
// Automatically open a file selected from another component
useEffect(() => {
  console.log("Initial file path:", initialFilePath);
  console.log("Files loaded:", files.length);

  if (!initialFilePath || files.length === 0) return;

  const matchingFile = files.find(
    (file) =>
      file.file_path.replace(/\\/g, "/") ===
      initialFilePath.replace(/\\/g, "/")
  );

  console.log("Matching file:", matchingFile);

  if (matchingFile) {
    pendingLineRef.current = initialLineNumber;
    handleFileSelect(matchingFile);
  }
}, [initialFilePath, initialLineNumber, files]);
  // Fetch selected file details
  const handleFileSelect = async (file) => {
    try {
      setSelectedFile(file);
      setFileDetails(null);
      setLoadingDetails(true);
      setError("");

      const response = await API.get("/repository/file", {
  params: {
    file_path: file.file_path,
    repository_name: repositoryName
  }
});
      setFileDetails(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to load file details."
      );
    } finally {
      setLoadingDetails(false);
    }
  };
useEffect(() => {
  if (!fileDetails || !selectedFile) return;

  const lineNumber = pendingLineRef.current;

  if (lineNumber) {
    const timer = setTimeout(() => {
      jumpToLine(lineNumber);
      pendingLineRef.current = null;
    }, 150);

    return () => clearTimeout(timer);
  }
}, [fileDetails, selectedFile]);
  // Search files
  const filteredFiles = files.filter((file) =>
    file.file_path.toLowerCase().includes(searchTerm.toLowerCase())
  );

  // Navigate to a function or class
  const jumpToLine = (line) => {
  if (!line) return;

  const lineElement = document.getElementById(
    `code-line-${line}`
  );

  if (lineElement) {
    lineElement.scrollIntoView({
      behavior: "smooth",
      block: "center"
    });

    lineElement.classList.add("code-line-highlight");

    setTimeout(() => {
      lineElement.classList.remove("code-line-highlight");
    }, 2500);
  }
};

  return (
    <div className="code-explorer-page">

      {/* Header */}
      <div className="code-explorer-header">
        <div>
          <div className="code-explorer-title">
            <FolderCode size={25} />
            <h1>Code Explorer</h1>
          </div>

          <p>
            Explore repository files, functions, classes and source code.
          </p>
        </div>

        <div className="code-explorer-file-count">
          <FileCode2 size={18} />
          {files.length} Python Files
        </div>
      </div>

      {error && (
        <div className="code-explorer-error">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      <div className="code-explorer-layout">

        {/* File Sidebar */}
        <aside className="code-file-sidebar">

          <div className="code-sidebar-heading">
            <FolderCode size={18} />
            <span>Repository Files</span>
          </div>

          <div className="code-file-search">
            <Search size={16} />

            <input
              type="text"
              placeholder="Search files..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>

          <div className="code-file-list">

            {loadingFiles ? (
              <div className="code-loading">
                <LoaderCircle className="code-spinner" size={22} />
                Loading files...
              </div>
            ) : filteredFiles.length === 0 ? (
              <div className="code-empty">
                No files found.
              </div>
            ) : (
              filteredFiles.map((file) => (
                <button
                  key={file.file_path}
                  className={`code-file-item ${
                    selectedFile?.file_path === file.file_path
                      ? "active"
                      : ""
                  }`}
                  onClick={() => handleFileSelect(file)}
                  title={file.file_path}
                >
                  <FileCode2 size={16} />

                  <span>{file.file_path}</span>

                  <ChevronRight size={14} />
                </button>
              ))
            )}

          </div>
        </aside>

        {/* Main Content */}
        <main className="code-explorer-main">

          {!selectedFile ? (
            <div className="code-welcome">
              <FolderCode size={55} />

              <h2>Select a Python file</h2>

              <p>
                Choose a file from the repository sidebar to explore
                its source code, functions and classes.
              </p>
            </div>
          ) : loadingDetails ? (
            <div className="code-loading-main">
              <LoaderCircle className="code-spinner" size={30} />
              Loading source code...
            </div>
          ) : fileDetails ? (
            <>
              {/* File Information */}
              <div className="code-file-information">

                <div className="code-breadcrumb">
                  <FolderCode size={17} />
                  <span>Repository</span>
                  <ChevronRight size={14} />
                  <strong>{fileDetails.file_name}</strong>
                </div>

                <div className="code-file-stats">
                  <span>
                    <FileCode2 size={15} />
                    {fileDetails.total_lines} Lines
                  </span>

                  <span>
                    <Braces size={15} />
                    {fileDetails.functions.length} Functions
                  </span>

                  <span>
                    <Layers size={15} />
                    {fileDetails.classes.length} Classes
                  </span>
                </div>

              </div>

              {/* Function and Class Explorer */}
              <div className="code-symbol-panel">

                <div className="code-symbol-section">
                  <h3>
                    <Braces size={17} />
                    Functions
                  </h3>

                  {fileDetails.functions.length === 0 ? (
                    <p className="code-no-symbols">
                      No functions found.
                    </p>
                  ) : (
                    <div className="code-symbol-list">
                      {fileDetails.functions.map((func, index) => (
                        <button
                          key={`${func.name}-${func.start_line}-${index}`}
                          onClick={() => jumpToLine(func.start_line)}
                          className="code-symbol-item"
                        >
                          <Code2 size={15} />
                          <span>{func.name}</span>
                          <small>L{func.start_line}</small>
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                <div className="code-symbol-section">
                  <h3>
                    <Layers size={17} />
                    Classes
                  </h3>

                  {fileDetails.classes.length === 0 ? (
                    <p className="code-no-symbols">
                      No classes found.
                    </p>
                  ) : (
                    <div className="code-symbol-list">
                      {fileDetails.classes.map((cls, index) => (
                        <button
                          key={`${cls.name}-${cls.start_line}-${index}`}
                          onClick={() => jumpToLine(cls.start_line)}
                          className="code-symbol-item"
                        >
                          <Layers size={15} />
                          <span>{cls.name}</span>
                          <small>L{cls.start_line}</small>
                        </button>
                      ))}
                    </div>
                  )}
                </div>

              </div>

              {/* Source Code Viewer */}
              <div className="code-source-panel">

                <div className="code-source-header">
                  <div>
                    <FileCode2 size={17} />
                    <strong>{fileDetails.file_name}</strong>
                  </div>

                  <span>Python</span>
                </div>

                <div className="code-source-content">

                 {fileDetails.source_code.split("\n").map((line, index) => {
  const highlightedLine = Prism.highlight(
    line || " ",
    Prism.languages.python,
    "python"
  );

  return (
    <div
      className="code-source-line"
      id={`code-line-${index + 1}`}
      key={index}
    >
      <span className="code-line-number">
        {index + 1}
      </span>

      <pre>
        <code
          className="language-python"
          dangerouslySetInnerHTML={{
            __html: highlightedLine
          }}
        />
      </pre>
    </div>
  );
})}

                </div>

              </div>
            </>
          ) : null}

        </main>
      </div>
    </div>
  );
}

export default CodeExplorer;
