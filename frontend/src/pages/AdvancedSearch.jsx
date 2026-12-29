
import { useState, useEffect } from "react";
import {
  Search,
  FileCode2,
  Braces,
  Layers,
  Code2,
  Sparkles,
  LoaderCircle,
  AlertCircle,
  ArrowUpRight,
  Database
} from "lucide-react";

import API from "../services/api";
import "../styles/AdvancedSearch.css";

function AdvancedSearch({ repositoryId, repositoryName }) {
  const [query, setQuery] = useState("");
  const [searchType, setSearchType] = useState("all");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [searched, setSearched] = useState(false);

  useEffect(() => {
  setQuery("");
  setResults([]);
  setError("");
  setSearched(false);
  setSearchType("all");
}, [repositoryId]);

  const searchOptions = [
    { value: "all", label: "All", icon: Search },
    { value: "files", label: "Files", icon: FileCode2 },
    { value: "functions", label: "Functions", icon: Braces },
    { value: "classes", label: "Classes", icon: Layers },
    { value: "keywords", label: "Keywords", icon: Code2 },
    { value: "semantic", label: "Semantic AI", icon: Sparkles }
  ];

  const handleSearch = async (event) => {
    event.preventDefault();

    if (!query.trim()) {
      setError("Please enter something to search.");
      return;
    }

    if (!repositoryId || !repositoryName) {
      setError("Please select a repository first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setResults([]);
      setSearched(true);

      const response = await API.get("/search", {
        params: {
          q: query.trim(),
          repository_name: repositoryName,
          repository_id: repositoryId,
          search_type: searchType,
          limit: 50
        }
      });

      setResults(response.data.results || []);

    } catch (err) {
      console.error("Advanced search error:", err);

      setError(
        err.response?.data?.detail ||
        "Unable to search the repository."
      );

    } finally {
      setLoading(false);
    }
  };

  const getResultIcon = (type) => {
    switch (type) {
      case "file":
        return <FileCode2 size={19} />;
      case "function":
        return <Braces size={19} />;
      case "class":
        return <Layers size={19} />;
      case "keyword":
        return <Code2 size={19} />;
      case "semantic":
        return <Sparkles size={19} />;
      default:
        return <FileCode2 size={19} />;
    }
  };

const openResult = (result) => {
  if (!result.file_path) return;

  window.dispatchEvent(
    new CustomEvent("reposage-open-file", {
      detail: {
        filePath: result.file_path,
        filename: result.file_path.split(/[\\/]/).pop(),
        lineNumber: result.line || result.start_line || null
      }
    })
  );
};

  return (
    <div className="advanced-search-page">

      <div className="advanced-search-header">
        <div>
          <span className="search-eyebrow">
            <Sparkles size={14} />
            REPOSITORY INTELLIGENCE
          </span>

          <h1>Advanced Search</h1>

          <p>
            Find files, functions, classes and relevant code
            across your Python repository.
          </p>

          {repositoryName && (
            <p className="active-search-repository">
              <Database size={14} />
              Searching: <strong>{repositoryName}</strong>
            </p>
          )}
        </div>
      </div>

      <div className="advanced-search-container">

        <form onSubmit={handleSearch} className="advanced-search-form">

          <div className="advanced-search-input">
            <Search size={21} />

            <input
              type="text"
              placeholder="Search your codebase..."
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />

            <button
              type="submit"
              disabled={loading || !repositoryId}
            >
              {loading ? (
                <LoaderCircle size={17} className="search-spinner" />
              ) : (
                <Search size={17} />
              )}
              Search
            </button>
          </div>

          <div className="search-filter-heading">
            SEARCH CATEGORY
          </div>

          <div className="search-filters">
            {searchOptions.map((option) => {
              const Icon = option.icon;

              return (
                <button
                  type="button"
                  key={option.value}
                  className={`search-filter ${
                    searchType === option.value ? "active" : ""
                  }`}
                  onClick={() => setSearchType(option.value)}
                >
                  <Icon size={16} />
                  {option.label}
                </button>
              );
            })}
          </div>

        </form>

        {error && (
          <div className="advanced-search-error">
            <AlertCircle size={18} />
            {error}
          </div>
        )}

        <div className="search-results-heading">
          <div>
            <h2>Search Results</h2>
            <p>
              {searched
                ? `${results.length} results found`
                : "Search your repository to see matching results."}
            </p>
          </div>

          <span className="search-mode">
            <Database size={15} />
            {searchType === "semantic" ? "Vector Search" : "Code Search"}
          </span>
        </div>

        {loading && (
          <div className="search-empty-state">
            <LoaderCircle size={28} className="search-spinner" />
            <p>Searching your repository...</p>
          </div>
        )}

        {!loading && searched && results.length === 0 && !error && (
          <div className="search-empty-state">
            <Search size={30} />
            <h3>No results found</h3>
            <p>Try another search term or category.</p>
          </div>
        )}

        {!loading && !searched && (
          <div className="search-empty-state">
            <Sparkles size={34} />
            <h3>Explore your codebase</h3>
            <p>
              Search for a function, class, filename or describe
              what you are looking for.
            </p>
          </div>
        )}

        {!loading && results.length > 0 && (
          <div className="advanced-search-results">

            {results.map((result, index) => (
              <div
                className="advanced-result-card"
                key={`${result.type}-${result.file_path}-${result.line || result.start_line || index}-${index}`}
              >

                <div className="result-card-top">

                  <div className={`result-type-icon ${result.type}`}>
                    {getResultIcon(result.type)}
                  </div>

                  <div className="result-main-info">
                    <h3>{result.name}</h3>

                    <span className="result-type-label">
                      {result.type}
                    </span>
                  </div>

                  <button
                    className="open-result-button"
                    onClick={() => openResult(result)}
                    title="Open in Code Explorer"
                  >
                    <ArrowUpRight size={18} />
                  </button>

                </div>

                <div className="result-file-path">
                  <FileCode2 size={15} />
                  {result.file_path}
                </div>

                {(result.line || result.start_line) && (
                  <div className="result-line-info">
                    Line {result.line || result.start_line}
                    {result.end_line && ` - ${result.end_line}`}
                  </div>
                )}

                {result.similarity !== undefined &&
                  result.similarity !== null && (
                    <div className="result-similarity">
                      Similarity: {(result.similarity * 100).toFixed(1)}%
                    </div>
                  )}

                {result.description && (
                  <p className="result-description">
                    {result.description}
                  </p>
                )}

                {result.code && (
                  <pre className="result-code-preview">
                    <code>{result.code.slice(0, 500)}</code>
                  </pre>
                )}

                <button
                  className="result-open-link"
                  onClick={() => openResult(result)}
                >
                  Open in Code Explorer
                  <ArrowUpRight size={15} />
                </button>

              </div>
            ))}

          </div>
        )}

      </div>
    </div>
  );
}

export default AdvancedSearch;
