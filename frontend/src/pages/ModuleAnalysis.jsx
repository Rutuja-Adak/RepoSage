
import { useEffect, useState } from "react";
import {
  Search,
  FileCode2,
  Braces,
  Layers,
  Package,
  LoaderCircle,
  AlertCircle,
  Sparkles,
  BrainCircuit
} from "lucide-react";

import API from "../services/api";
import "../styles/ModuleAnalysis.css";

function ModuleAnalysis({ repositoryId, repositoryName }) {
  const [modules, setModules] = useState([]);
  const [selectedModule, setSelectedModule] = useState(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // AI explanation states
  const [explanation, setExplanation] = useState("");
  const [explaining, setExplaining] = useState(false);
  const [explanationError, setExplanationError] = useState("");

 useEffect(() => {
  const fetchModules = async () => {
    try {
      setLoading(true);
      setError("");
      setModules([]);
      setSelectedModule(null);
      setExplanation("");
      setExplanationError("");

      if (!repositoryId || !repositoryName) {
        return;
      }

      const response = await API.get("/repository/modules", {
        params: {
          repository_name: repositoryName
        }
      });

      const data = response.data.modules || [];

      setModules(data);

      if (data.length > 0) {
        setSelectedModule(data[0]);
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to load module analysis."
      );
    } finally {
      setLoading(false);
    }
  };

  fetchModules();
}, [repositoryId, repositoryName]);
  const handleModuleSelect = (module) => {
    setSelectedModule(module);
    setExplanation("");
    setExplanationError("");
  };

  // Generate AI explanation
  const handleExplainModule = async () => {
    if (!selectedModule) return;

    try {
      setExplaining(true);
      setExplanation("");
      setExplanationError("");

      const response = await API.get("/repository/explain-module", {
  params: {
    file_path: selectedModule.file_path,
    repository_name: repositoryName
  }
});

      setExplanation(
        response.data.explanation ||
        "No explanation was generated."
      );

    } catch (err) {
      setExplanationError(
        err.response?.data?.detail ||
        "Unable to generate module explanation."
      );
    } finally {
      setExplaining(false);
    }
  };

  const filteredModules = modules.filter((module) =>
    module.file_path.toLowerCase().includes(searchTerm.toLowerCase())
  );

  if (loading) {
    return (
      <div className="module-message">
        <LoaderCircle size={25} className="module-spinner" />
        Analyzing repository modules...
      </div>
    );
  }

  if (error) {
    return (
      <div className="module-message module-error">
        <AlertCircle size={20} />
        {error}
      </div>
    );
  }

  return (
    <div className="module-analysis-page">

      <div className="module-header">
        <div>
          <h1>Module Analysis</h1>
          <p>
            Understand the structure and components of your Python modules.
          </p>
        </div>
      </div>

      <div className="module-stats">

        <div className="module-stat-card">
          <Package size={21} />
          <div>
            <h3>{modules.length}</h3>
            <p>Total Modules</p>
          </div>
        </div>

        <div className="module-stat-card">
          <Braces size={21} />
          <div>
            <h3>
              {modules.reduce(
                (total, module) => total + module.total_functions, 0
              )}
            </h3>
            <p>Functions</p>
          </div>
        </div>

        <div className="module-stat-card">
          <Layers size={21} />
          <div>
            <h3>
              {modules.reduce(
                (total, module) => total + module.total_classes, 0
              )}
            </h3>
            <p>Classes</p>
          </div>
        </div>

      </div>

      <div className="module-analysis-layout">

        <aside className="module-sidebar">

          <div className="module-sidebar-heading">
            <FileCode2 size={18} />
            <h3>Python Modules</h3>
          </div>

          <div className="module-search">
            <Search size={16} />
            <input
              type="text"
              placeholder="Search modules..."
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
            />
          </div>

          <div className="module-list">
            {filteredModules.map((module) => (
              <button
                key={module.file_path}
                className={`module-list-item ${
                  selectedModule?.file_path === module.file_path
                    ? "active"
                    : ""
                }`}
                onClick={() => handleModuleSelect(module)}
              >
                <FileCode2 size={16} />
                <span>{module.file_name}</span>
              </button>
            ))}

            {filteredModules.length === 0 && (
              <p className="module-empty">No modules found.</p>
            )}
          </div>

        </aside>

        <main className="module-details">

          {!selectedModule ? (
            <div className="module-empty-details">
              Select a module to explore its details.
            </div>
          ) : (
            <>

              <div className="module-detail-header">
                <div>
                  <span className="module-label">SELECTED MODULE</span>
                  <h2>{selectedModule.file_name}</h2>
                  <p>{selectedModule.file_path}</p>
                </div>
              </div>

              <div className="module-detail-stats">

                <div>
                  <span>Lines of Code</span>
                  <strong>{selectedModule.total_lines}</strong>
                </div>

                <div>
                  <span>Functions</span>
                  <strong>{selectedModule.total_functions}</strong>
                </div>

                <div>
                  <span>Classes</span>
                  <strong>{selectedModule.total_classes}</strong>
                </div>

                <div>
                  <span>Imports</span>
                  <strong>{selectedModule.total_imports}</strong>
                </div>

              </div>

              <section className="module-detail-section">
                <h3>
                  <Braces size={18} />
                  Functions
                </h3>

                {selectedModule.functions.length > 0 ? (
                  <div className="module-tags">
                    {selectedModule.functions.map((func) => (
                      <span key={func}>{func}()</span>
                    ))}
                  </div>
                ) : (
                  <p className="module-no-data">No functions defined.</p>
                )}
              </section>

              <section className="module-detail-section">
                <h3>
                  <Layers size={18} />
                  Classes
                </h3>

                {selectedModule.classes.length > 0 ? (
                  <div className="module-tags">
                    {selectedModule.classes.map((cls) => (
                      <span key={cls}>{cls}</span>
                    ))}
                  </div>
                ) : (
                  <p className="module-no-data">No classes defined.</p>
                )}
              </section>

              <section className="module-detail-section">
                <h3>
                  <Package size={18} />
                  Imported Modules
                </h3>

                {selectedModule.imports.length > 0 ? (
                  <div className="module-import-list">
                    {selectedModule.imports.map((item, index) => (
                      <div key={`${item}-${index}`}>
                        <Package size={15} />
                        <span>{item}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="module-no-data">No imports found.</p>
                )}
              </section>

              {/* AI Module Explanation */}

              <section className="ai-module-section">

                <div className="ai-module-heading">
                  <div>
                    <h3>
                      <BrainCircuit size={21} />
                      AI Module Explanation
                    </h3>
                    <p>
                      Understand this module with an AI-generated explanation.
                    </p>
                  </div>

                  <button
                    className="explain-module-button"
                    onClick={handleExplainModule}
                    disabled={explaining}
                  >
                    {explaining ? (
                      <>
                        <LoaderCircle size={17} className="module-spinner" />
                        Analyzing...
                      </>
                    ) : (
                      <>
                        <Sparkles size={17} />
                        Explain Module
                      </>
                    )}
                  </button>
                </div>

                {explanationError && (
                  <div className="ai-module-error">
                    <AlertCircle size={18} />
                    {explanationError}
                  </div>
                )}

                {explaining && (
                  <div className="ai-module-loading">
                    <LoaderCircle
                      size={22}
                      className="module-spinner"
                    />
                    <span>
                      AI is analyzing {selectedModule.file_name}...
                    </span>
                  </div>
                )}

                {explanation && !explaining && (
                  <div className="ai-module-result">
                    <div className="ai-result-label">
                      <Sparkles size={16} />
                      GENERATED EXPLANATION
                    </div>

                    <div className="ai-explanation-content">
                      {explanation}
                    </div>
                  </div>
                )}

                {!explanation && !explaining && !explanationError && (
                  <div className="ai-module-placeholder">
                    <BrainCircuit size={30} />
                    <p>
                      Click Explain Module to understand how this Python
                      file works.
                    </p>
                  </div>
                )}

              </section>

            </>
          )}

        </main>

      </div>
    </div>
  );
}

export default ModuleAnalysis;
