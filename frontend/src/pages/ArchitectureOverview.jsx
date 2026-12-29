
import { useEffect, useState } from "react";
import {
  Folder,
  FolderOpen,
  FileCode2,
  ChevronRight,
  ChevronDown,
  LoaderCircle,
  AlertCircle,
  RefreshCw
} from "lucide-react";

import API from "../services/api";
import "../styles/ArchitectureOverview.css";

function TreeNode({ node, onFileSelect }) {
  const [expanded, setExpanded] = useState(true);

  const isFolder = node.type === "folder";

  return (
    <div className="architecture-tree-node">
      <div
        className="architecture-tree-item"
        onClick={() => {
          if (isFolder) {
            setExpanded(!expanded);
          } else {
            onFileSelect(node.path);
          }
        }}
      >
        {isFolder ? (
          expanded ? (
            <ChevronDown size={16} />
          ) : (
            <ChevronRight size={16} />
          )
        ) : (
          <span className="architecture-tree-spacer" />
        )}

        {isFolder ? (
          expanded ? (
            <FolderOpen size={17} />
          ) : (
            <Folder size={17} />
          )
        ) : (
          <FileCode2 size={17} />
        )}

        <span>{node.name}</span>
      </div>

      {isFolder && expanded && (
        <div className="architecture-tree-children">
          {node.children?.map((child, index) => (
            <TreeNode
              key={`${child.name}-${index}`}
              node={child}
              onFileSelect={onFileSelect}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function ArchitectureOverview({ repositoryId, repositoryName }) {
  const [structure, setStructure] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchStructure = async () => {
    try {
      setLoading(true);
      setError("");

      if (!repositoryId || !repositoryName) {
  setStructure(null);
  return;
}

const response = await API.get("/repository/structure", {
  params: {
    repository_name: repositoryName
  }
});
      setStructure(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to load repository structure."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
  setStructure(null);
  fetchStructure();
}, [repositoryId, repositoryName]);
  const countItems = (node) => {
    if (!node) return { files: 0, folders: 0 };

    let files = node.type === "file" ? 1 : 0;
    let folders = node.type === "folder" ? 1 : 0;

    node.children?.forEach((child) => {
      const result = countItems(child);
      files += result.files;
      folders += result.folders;
    });

    return { files, folders };
  };

  const totals = countItems(structure);

  const handleFileSelect = (filePath) => {
    const filename = filePath.split("/").pop();

    window.dispatchEvent(
      new CustomEvent("reposage-open-file", {
        detail: { filePath, filename }
      })
    );
  };

  return (
    <div className="architecture-page">
      <div className="architecture-header">
        <div>
          <h1>Architecture Overview</h1>
          <p>Explore your repository's folder and file structure.</p>
        </div>

        <button
          className="architecture-refresh"
          onClick={fetchStructure}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      <div className="architecture-stats">
        <div className="architecture-stat-card">
          <Folder size={20} />
          <div>
            <h3>{totals.folders}</h3>
            <p>Folders</p>
          </div>
        </div>

        <div className="architecture-stat-card">
          <FileCode2 size={20} />
          <div>
            <h3>{totals.files}</h3>
            <p>Files</p>
          </div>
        </div>
      </div>

      <div className="architecture-content">
        {loading ? (
          <div className="architecture-message">
            <LoaderCircle className="architecture-spinner" size={24} />
            Loading repository structure...
          </div>
        ) : error ? (
          <div className="architecture-message architecture-error">
            <AlertCircle size={20} />
            {error}
          </div>
        ) : structure ? (
          <div className="architecture-tree">
            <TreeNode
              node={structure}
              onFileSelect={handleFileSelect}
            />
          </div>
        ) : (
          <div className="architecture-message">
            No repository structure found.
          </div>
        )}
      </div>
    </div>
  );
}

export default ArchitectureOverview;
