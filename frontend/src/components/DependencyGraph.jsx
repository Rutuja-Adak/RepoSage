
import { useEffect, useMemo, useState } from "react";

import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  MarkerType,
} from "@xyflow/react";

import "@xyflow/react/dist/style.css";
import API from "../services/api";
import "../styles/DependencyGraph.css";

function DependencyGraph({ repositoryId }) {
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [relationships, setRelationships] = useState([]);
  const [selectedFunction, setSelectedFunction] = useState(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Fetch function relationships from backend
  useEffect(() => {
    const fetchRelationships = async () => {
      try {
        setLoading(true);
        setError("");

        if (!repositoryId) {
  setRelationships([]);
  setNodes([]);
  setEdges([]);
  setLoading(false);
  return;
}

const response = await API.get("/relationships", {
  params: {
    repository_id: repositoryId
  }
});
        const data = response.data.relationships || [];

       // Remove exact duplicate relationship records
const uniqueData = [
  ...new Map(
    data.map((item) => [
      `${item.caller}-${item.callee}-${item.source_file}-${item.line_number}-${item.target_file}-${item.target_start_line}`,
      item,
    ])
  ).values(),
];

setRelationships(uniqueData);

        // Collect unique function names
      const getCallerId = (item) =>
  item.caller_qualified_name || item.caller;

const getCalleeId = (item) =>
  item.target_qualified_name || item.callee;

const functionIds = [
  ...new Set(
    uniqueData.flatMap((item) => [
      getCallerId(item),
      getCalleeId(item),
    ])
  ),
];

        // Create graph nodes
       const graphNodes = functionIds.map((id, index) => ({
          id,
          position: {
            x: (index % 4) * 240,
            y: Math.floor(index / 4) * 150,
          },
          data: {
            label: id,
          },
          style: {
            background: "#151d2b",
            color: "#e8eef7",
            border: "1px solid #3b8f72",
            borderRadius: "10px",
            padding: "14px 18px",
            width: 190,
            fontSize: "13px",
            fontWeight: 600,
            textAlign: "center",
            boxShadow: "0 5px 18px rgba(0,0,0,0.2)",
          },
        }));

        // Remove duplicate caller-callee connections
       const uniqueRelationships = [
  ...new Map(
    uniqueData.map((item) => [
      `${getCallerId(item)}-${getCalleeId(item)}`,
      item,
    ])
  ).values(),
];

        // Create directional graph edges
        const graphEdges = uniqueRelationships.map((item, index) => ({
  id: `edge-${index}`,
  source: getCallerId(item),
  target: getCalleeId(item),
  type: "smoothstep",
  markerEnd: {
    type: MarkerType.ArrowClosed,
    color: "#65d6a1",
  },
  style: {
    stroke: "#65d6a1",
    strokeWidth: 1.8,
  },
}));

        setNodes(graphNodes);
        setEdges(graphEdges);

      } catch (err) {
        console.error("Dependency graph error:", err);

        setError(
          "Could not load relationships. Make sure the backend is running and upload a repository first."
        );

      } finally {
        setLoading(false);
      }
    };

    fetchRelationships();
 }, [repositoryId, setNodes, setEdges]);
 useEffect(() => {
  setSelectedFunction(null);
  setSearchTerm("");
}, [repositoryId]);

  // Get selected function details
  const selectedDetails = useMemo(() => {
  if (!selectedFunction) return null;

  return {
    callers: relationships.filter(
      (item) =>
        (item.target_qualified_name || item.callee) === selectedFunction
    ),

    dependencies: relationships.filter(
      (item) =>
        (item.caller_qualified_name || item.caller) === selectedFunction
    ),
  };
}, [selectedFunction, relationships]);

  // Handle clicking a function node
  const handleNodeClick = (_, node) => {
    const functionName = node.id;

    setSelectedFunction(functionName);

    const connectedFunctions = new Set([functionName]);

    relationships.forEach((item) => {
  const callerId =
    item.caller_qualified_name || item.caller;

  const calleeId =
    item.target_qualified_name || item.callee;

  if (callerId === functionName) {
    connectedFunctions.add(calleeId);
  }

  if (calleeId === functionName) {
    connectedFunctions.add(callerId);
  }
});

    // Highlight selected and connected nodes
    setNodes((currentNodes) =>
      currentNodes.map((currentNode) => {
        const isConnected = connectedFunctions.has(
          currentNode.id
        );

        const isSelected = currentNode.id === functionName;

        return {
          ...currentNode,
          style: {
            ...currentNode.style,

            background: isSelected
              ? "#245c48"
              : isConnected
              ? "#203a32"
              : "#151d2b",

            border: isSelected
              ? "2px solid #65d6a1"
              : isConnected
              ? "1px solid #65d6a1"
              : "1px solid #293649",

            opacity: isConnected ? 1 : 0.35,
          },
        };
      })
    );

    // Highlight connected edges
    setEdges((currentEdges) =>
      currentEdges.map((edge) => {
        const isConnected =
          edge.source === functionName ||
          edge.target === functionName;

        return {
          ...edge,
          style: {
            ...edge.style,
            stroke: isConnected
              ? "#65d6a1"
              : "#394456",
            strokeWidth: isConnected ? 2.8 : 1,
            opacity: isConnected ? 1 : 0.2,
          },
        };
      })
    );
  };

  // Search functions
  const filteredNodes = nodes.filter((node) =>
    node.id
      .toLowerCase()
      .includes(searchTerm.toLowerCase())
  );

  // Handle selecting a search result
  const handleSearchSelect = (functionName) => {
    const node = nodes.find(
      (item) => item.id === functionName
    );

    if (node) {
      handleNodeClick(null, node);
    }

    setSearchTerm(functionName);
  };

  // Reset graph highlighting
  const clearSelection = () => {
    setSelectedFunction(null);
    setSearchTerm("");

    setNodes((currentNodes) =>
      currentNodes.map((node) => ({
        ...node,
        style: {
          ...node.style,
          background: "#151d2b",
          border: "1px solid #3b8f72",
          opacity: 1,
        },
      }))
    );

    setEdges((currentEdges) =>
      currentEdges.map((edge) => ({
        ...edge,
        style: {
          ...edge.style,
          stroke: "#65d6a1",
          strokeWidth: 1.8,
          opacity: 1,
        },
      }))
    );
  };

  // Loading state
  if (loading) {
    return (
      <div className="dependency-state">
        <div className="dependency-spinner"></div>
        <p>Building your dependency graph...</p>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="dependency-state dependency-error">
        <h3>Unable to load graph</h3>
        <p>{error}</p>
      </div>
    );
  }

  // Empty state
  if (relationships.length === 0) {
    return (
      <div className="dependency-state">
        <h3>No relationships found</h3>
        <p>
          Upload a Python repository to generate its
          dependency graph.
        </p>
      </div>
    );
  }

  return (
    <div className="dependency-page">

      {/* Page heading */}
      <div className="dependency-heading">
        <div>
          <span className="dependency-eyebrow">
            CODE INTELLIGENCE
          </span>

          <h2>Dependency Graph</h2>

          <p>
            Explore how functions in your repository
            call one another.
          </p>
        </div>

        <div className="dependency-stats">
          <div className="dependency-stat">
            <strong>{nodes.length}</strong>
            <span>Functions</span>
          </div>

          <div className="dependency-stat">
            <strong>{edges.length}</strong>
            <span>Relationships</span>
          </div>
        </div>
      </div>

      {/* Function search */}
      <div className="dependency-search">
        <input
          type="text"
          placeholder="Search functions..."
          value={searchTerm}
          onChange={(event) =>
            setSearchTerm(event.target.value)
          }
        />

        {searchTerm && (
          <div className="dependency-search-results">
            {filteredNodes.length > 0 ? (
              filteredNodes.slice(0, 8).map((node) => (
                <button
                  key={node.id}
                  onClick={() =>
                    handleSearchSelect(node.id)
                  }
                >
                  {node.id}
                </button>
              ))
            ) : (
              <p>No functions found.</p>
            )}
          </div>
        )}
      </div>

      {/* Graph legend */}
      <div className="dependency-legend">
        <span className="legend-line"></span>
        <span>Calls another function</span>
        <span className="legend-hint">
          Click a node to inspect it
        </span>
      </div>

      <div className="dependency-workspace">

        {/* Interactive graph */}
        <div className="dependency-canvas">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onNodeClick={handleNodeClick}
            fitView
            fitViewOptions={{ padding: 0.2 }}
            minZoom={0.2}
            maxZoom={1.8}
          >
            <Background
              color="#293344"
              gap={22}
              size={1}
            />

            <Controls />

            <MiniMap
              nodeColor="#3b8f72"
              maskColor="rgba(5, 10, 18, 0.7)"
            />
          </ReactFlow>
        </div>

        {/* Function inspector */}
        <aside className="dependency-details">

          {selectedFunction && selectedDetails ? (
            <>
              <span className="dependency-eyebrow">
                FUNCTION DETAILS
              </span>

              <h3>{selectedFunction}</h3>

              {/* Dependencies */}
              <div className="detail-section">
                <h4>
                  Dependencies
                  <span>
                    {selectedDetails.dependencies.length}
                  </span>
                </h4>

                {selectedDetails.dependencies.length > 0 ? (
                  selectedDetails.dependencies.map(
                    (item, index) => (
                      <div
                        className="dependency-item"
                        key={`dep-${index}`}
                      >
                        <strong>{item.callee}</strong>

                        <small>
                          {item.source_file} · Line{" "}
                          {item.line_number}
                        </small>
                      </div>
                    )
                  )
                ) : (
                  <p className="detail-empty">
                    No outgoing function calls found.
                  </p>
                )}
              </div>

              {/* Callers */}
              <div className="detail-section">
                <h4>
                  Called By
                  <span>
                    {selectedDetails.callers.length}
                  </span>
                </h4>

                {selectedDetails.callers.length > 0 ? (
                  selectedDetails.callers.map(
                    (item, index) => (
                      <div
                        className="dependency-item"
                        key={`caller-${index}`}
                      >
                        <strong>{item.caller}</strong>

                        <small>
                          {item.source_file} · Line{" "}
                          {item.line_number}
                        </small>
                      </div>
                    )
                  )
                ) : (
                  <p className="detail-empty">
                    No callers found.
                  </p>
                )}
              </div>

              {/* Clear selection */}
              <button
                className="clear-selection"
                onClick={clearSelection}
              >
                Clear selection
              </button>
            </>
          ) : (
            <div className="dependency-empty-details">
              <div className="details-icon">⌘</div>

              <h3>Function Inspector</h3>

              <p>
                Select any function in the graph to see
                what it calls and which functions call it.
              </p>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}

export default DependencyGraph;
