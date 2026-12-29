
import { useEffect, useState } from "react";
import {
  Search,
  GitBranch,
  AlertTriangle,
  FileCode2,
  ArrowDownRight,
  LoaderCircle,
  Network,
} from "lucide-react";

import API from "../services/api";
import "../styles/ImpactAnalyzer.css";

function ImpactAnalyzer({ repositoryId, repositoryName }) {
  const [functionName, setFunctionName] = useState("");
  const [impactData, setImpactData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
 useEffect(() => {
  setFunctionName("");
  setImpactData(null);
  setError("");
  setLoading(false);
}, [repositoryId]);

  const analyzeImpact = async (event) => {
    event.preventDefault();

    if (!functionName.trim()) {
      setError("Please enter a function name.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setImpactData(null);

      if (!repositoryId) {
  setError("Please select a repository first.");
  return;
}

const response = await API.get(
  `/impact/${encodeURIComponent(functionName.trim())}`,
  {
    params: {
      repository_id: repositoryId
    }
  }
);
console.log("Selected Repository ID:", repositoryId);
console.log("Impact API Response:", response.data);
setImpactData(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to analyze function impact. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="impact-page">

      {/* Page Heading */}
      <div className="impact-heading">
        <span className="impact-eyebrow">
          CODE INTELLIGENCE
        </span>

        <h2>Change Impact Analyzer</h2>

        <p>
          Discover which functions and files could be affected
          when you modify a function.
        </p>
        {repositoryName && (
  <span className="impact-repository">
    <GitBranch size={14} />
    Analyzing: {repositoryName}
  </span>
)}
      </div>

      {/* Search Section */}
      <div className="impact-search-card">

        <div className="impact-card-title">
          <GitBranch size={20} />

          <div>
            <h3>Analyze Function</h3>
            <p>
              Enter a Python function name to trace its impact.
            </p>
          </div>
        </div>

        <form onSubmit={analyzeImpact}>
          <div className="impact-input-wrapper">
            <Search size={18} />

            <input
              type="text"
              placeholder="e.g. save_document_chunks"
              value={functionName}
              onChange={(event) =>
                setFunctionName(event.target.value)
              }
            />
          </div>

          <button type="submit" disabled={loading}>
            {loading ? (
              <>
                <LoaderCircle
                  size={17}
                  className="impact-spin"
                />
                Analyzing...
              </>
            ) : (
              <>
                <Network size={17} />
                Analyze Impact
              </>
            )}
          </button>
        </form>

      </div>

      {/* Error Message */}
      {error && (
        <div className="impact-error">
          <AlertTriangle size={18} />
          {error}
        </div>
      )}

      {/* Impact Results */}
      {impactData && (
        <div className="impact-results">

          {/* Summary */}
          <div className="impact-summary">
            <div>
              <span>ANALYZED FUNCTION</span>
              <h3>{impactData.function}</h3>
            </div>

            <div className="impact-total">
              <strong>
                {impactData.total_impacted_functions}
              </strong>
              <span>Impacted Functions</span>
            </div>
          </div>

          {/* Results Heading */}
          <div className="impact-list-heading">
            <div>
              <h3>Impact Analysis Results</h3>
              <p>
                Complete list of functions that may be affected
                by this change.
              </p>
            </div>
          </div>

          {/* Impacted Functions */}
          {impactData.impacted_functions.length > 0 ? (
            <div className="impact-function-list">

              {impactData.impacted_functions.map((item, index) => (
                <div
                  className="impact-function-card"
                  key={`${item.function}-${item.file}-${item.line}-${index}`}
                >
                  <div className="impact-function-icon">
                    <FileCode2 size={20} />
                  </div>

                  <div className="impact-function-info">
                    <h4>{item.function}</h4>

                    <p>{item.file}</p>

                    <button
  type="button"
  className="impact-line-link"
  onClick={() => {
  console.log("Impact file:", item.file);

  window.dispatchEvent(
    new CustomEvent("reposage-open-file", {
      detail: {
        filePath: item.file,
        lineNumber: item.line
      }
    })
  );
}}
>
  <ArrowDownRight size={14} />
  Line {item.line}
  {" · "}
  Depth {item.depth}
</button>
                  </div>

                  <span
                    className={`impact-type ${
                      item.depth === 1
                        ? "direct"
                        : "indirect"
                    }`}
                  >
                    {item.depth === 1
                      ? "Direct"
                      : "Indirect"}
                  </span>
                </div>
              ))}

            </div>
          ) : (
            <div className="impact-empty">
              <Network size={30} />

              <h4>No impacted functions found</h4>

              <p>
                No callers were found in the stored relationship data.
              </p>
            </div>
          )}

        </div>
      )}

    </div>
  );
}

export default ImpactAnalyzer;
