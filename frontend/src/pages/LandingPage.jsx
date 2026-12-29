
import { Link } from "react-router-dom";
import {
  ArrowRight,
 
  Code2,
  BrainCircuit,
  Network,
  Search,
  FileCode2,
  GitBranch,
  Layers3,
  Zap,
  ShieldCheck,
  Upload,
  MessageSquareText,
  Sparkles,
  Menu,
  X,
  ChevronRight,
  Terminal,
  Database,
  Workflow,
} from "lucide-react";

import { useState } from "react";
import "../styles/LandingPage.css";

const features = [
  {
    icon: BrainCircuit,
    title: "AI Code Assistant",
    description:
      "Ask questions about your Python codebase and get intelligent answers powered by RAG.",
    color: "purple",
  },
  {
    icon: Network,
    title: "Dependency Analysis",
    description:
      "Visualize relationships between functions, modules, and files in your repository.",
    color: "blue",
  },
  {
    icon: FileCode2,
    title: "Code Explorer",
    description:
      "Explore source files, functions, classes, and understand your project structure.",
    color: "cyan",
  },
  {
    icon: GitBranch,
    title: "Impact Analysis",
    description:
      "Discover which functions and components may be affected by a code change.",
    color: "green",
  },
  {
    icon: Layers3,
    title: "Architecture Overview",
    description:
      "Understand your repository architecture through an organized project overview.",
    color: "orange",
  },
  {
    icon: Search,
    title: "Advanced Search",
    description:
      "Find functions, classes, and relevant code snippets across your repository.",
    color: "pink",
  },
];

const steps = [
  {
    number: "01",
    icon: Upload,
    title: "Upload your project",
    description:
      "Upload your Python project as a ZIP file and let RepoSage process your codebase.",
  },
  {
    number: "02",
    icon: Database,
    title: "Analyze your code",
    description:
      "RepoSage extracts code structures, creates embeddings, and understands relationships.",
  },
  {
    number: "03",
    icon: MessageSquareText,
    title: "Ask and explore",
    description:
      "Ask questions, get AI explanations, explore dependencies, and understand your code.",
  },
];

function LandingPage() {
  const [menuOpen, setMenuOpen] = useState(false);

  const closeMenu = () => setMenuOpen(false);

  return (
    <div className="landing-page">
      {/* NAVBAR */}
      <header className="landing-navbar">
        <div className="landing-nav-container">
          <Link to="/" className="landing-logo" onClick={closeMenu}>
            <div className="landing-logo-icon">
              <Code2 size={23} />
            </div>
            <span>
              Repo<span>Sage</span>
            </span>
          </Link>

          <button
            className="landing-menu-toggle"
            onClick={() => setMenuOpen(!menuOpen)}
            aria-label="Toggle navigation"
            aria-expanded={menuOpen}
          >
            {menuOpen ? <X size={24} /> : <Menu size={24} />}
          </button>

          <nav className={`landing-nav-links ${menuOpen ? "active" : ""}`}>
            <a href="#features" onClick={closeMenu}>
              Features
            </a>
            <a href="#how-it-works" onClick={closeMenu}>
              How it works
            </a>
            <a href="#about" onClick={closeMenu}>
              About
            </a>

            <Link
              to="/dashboard"
              className="landing-nav-button"
              onClick={closeMenu}
            >
              Open Workspace <ArrowRight size={16} />
            </Link>
          </nav>
        </div>
      </header>

      {/* HERO */}
      <section className="landing-hero">
        <div className="landing-hero-glow landing-glow-one"></div>
        <div className="landing-hero-glow landing-glow-two"></div>

        <div className="landing-hero-content">
          <div className="landing-badge">
            <Sparkles size={14} />
            <span>AI-Powered Code Intelligence</span>
          </div>

          <h1>
            Understand your code.
            <br />
            <span>Build with confidence.</span>
          </h1>

          <p className="landing-hero-description">
            Meet RepoSage — your intelligent Python codebase assistant.
            Explore repositories, understand complex code, discover
            dependencies, and get AI-powered answers in seconds.
          </p>

          <div className="landing-hero-actions">
            <Link to="/dashboard" className="landing-primary-button">
              Get Started <ArrowRight size={18} />
            </Link>

            <a href="#features" className="landing-secondary-button">
              Explore Features <ChevronRight size={17} />
            </a>
          </div>

          <div className="landing-hero-note">
            <ShieldCheck size={16} />
            <span>Built for developers who want to understand code faster.</span>
          </div>
        </div>
      </section>

      {/* FEATURES */}
      <section className="landing-features" id="features">
        <div className="landing-section-heading">
          <div className="landing-section-badge">POWERFUL CAPABILITIES</div>
          <h2>
            Everything you need to
            <br />
            <span>understand your codebase.</span>
          </h2>
          <p>
            From intelligent code explanations to dependency visualization,
            RepoSage brings your entire Python project into focus.
          </p>
        </div>

        <div className="landing-feature-grid">
          {features.map((feature, index) => {
            const Icon = feature.icon;

            return (
              <div className="landing-feature-card" key={index}>
                <div className={`feature-icon ${feature.color}`}>
                  <Icon size={23} />
                </div>

                <h3>{feature.title}</h3>
                <p>{feature.description}</p>

                <Link to="/dashboard" className="feature-link">
                  Explore feature <ArrowRight size={15} />
                </Link>
              </div>
            );
          })}
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="landing-workflow" id="how-it-works">
        <div className="landing-section-heading">
          <div className="landing-section-badge">SIMPLE WORKFLOW</div>
          <h2>
            From code to <span>clarity.</span>
          </h2>
          <p>
            Get started with your Python repository in three simple steps.
          </p>
        </div>

        <div className="landing-steps">
          {steps.map((step, index) => {
            const Icon = step.icon;

            return (
              <div className="landing-step" key={step.number}>
                <div className="step-top">
                  <div className="step-icon">
                    <Icon size={25} />
                  </div>
                  <span>{step.number}</span>
                </div>

                <h3>{step.title}</h3>
                <p>{step.description}</p>

                {index !== steps.length - 1 && (
                  <div className="step-connector">
                    <ArrowRight size={19} />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* ABOUT / CTA */}
      <section className="landing-about" id="about">
        <div className="landing-about-card">
          <div className="about-glow"></div>

          <div className="landing-about-content">
            <div className="landing-section-badge">
              <Sparkles size={13} /> YOUR CODEBASE, SIMPLIFIED
            </div>

            <h2>
              Spend less time
              <br />
              searching. <span>Understand more.</span>
            </h2>

            <p>
              Let AI help you navigate complex Python projects, discover
              relationships, and make better development decisions.
            </p>

            <Link to="/dashboard" className="landing-primary-button">
              Start Exploring <ArrowRight size={18} />
            </Link>
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="landing-footer">
        <div className="landing-footer-main">
          <Link to="/" className="landing-logo">
            <div className="landing-logo-icon">
              <Code2 size={21} />
            </div>
            <span>
              Repo<span>Sage</span>
            </span>
          </Link>

          <p>
            AI-powered intelligence for understanding Python codebases.
          </p>

          <Link to="/dashboard" className="footer-workspace-link">
            Open Workspace <ArrowRight size={15} />
          </Link>
        </div>

        <div className="landing-footer-bottom">
          <span>© {new Date().getFullYear()} RepoSage. All rights reserved.</span>
          <span>Built for developers. Powered by AI.</span>
        </div>
      </footer>
    </div>
  );
}

export default LandingPage;
