"""Personalized learning roadmap generator with curated topic blueprints and resources."""

from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.orm import Session, joinedload

from app.models.job import Job, JobSkill
from app.models.resume import Resume
from app.models.roadmap import AnalysisHistory, LearningProgress, LearningRoadmap
from app.models.user import User
from app.services.matching_service import analyze_skill_gaps

CURATED_SKILL_ROADMAPS: Dict[str, Dict[str, Any]] = {
    "Power BI": {
        "resource_title": "Microsoft Learn — Get Started with Power BI",
        "resource_url": "https://learn.microsoft.com/en-us/training/powerplatform/power-bi",
        "topics": [
            ("Introduction to Power BI", "Understand Power BI Desktop, Service, and BI workflow fundamentals."),
            ("Data import and cleaning", "Connect data sources and clean/transform datasets using Power Query."),
            ("Data modeling", "Design star schemas, table relationships, and cardinality rules."),
            ("DAX fundamentals", "Write calculated columns and measures using core DAX functions."),
            ("Dashboard creation", "Build interactive reports, KPI cards, slicers, and drill-through views."),
        ],
    },
    "SQL": {
        "resource_title": "PostgreSQL Official Tutorial — SQL Language",
        "resource_url": "https://www.postgresql.org/docs/current/tutorial-sql.html",
        "topics": [
            ("Relational querying basics", "Master SELECT, WHERE, ORDER BY, LIMIT, and filtering predicates."),
            ("Joins and aggregations", "Combine tables with INNER/LEFT JOIN, GROUP BY, and HAVING."),
            ("Subqueries and CTEs", "Structure readable analytical queries using Common Table Expressions."),
            ("Window functions", "Use ROW_NUMBER, RANK, LAG, and running totals for analytics."),
            ("Query optimization", "Understand B-tree indexes, EXPLAIN plans, and schema normalization."),
        ],
    },
    "Python": {
        "resource_title": "Official Python Tutorial",
        "resource_url": "https://docs.python.org/3/tutorial/",
        "topics": [
            ("Core syntax and data structures", "Work fluently with lists, dicts, sets, tuples, and comprehensions."),
            ("Functions and OOP", "Write modular functions, classes, type hints, and clean packages."),
            ("File I/O and error handling", "Handle CSV/JSON files, exceptions, and virtual environments."),
            ("Standard library and testing", "Write automated unit tests with pytest and pathlib/datetime."),
        ],
    },
    "Machine Learning": {
        "resource_title": "Scikit-learn User Guide",
        "resource_url": "https://scikit-learn.org/stable/user_guide.html",
        "topics": [
            ("Supervised vs. unsupervised learning", "Understand regression, classification, and clustering problem framing."),
            ("Train-test split and pipelines", "Prevent data leakage using scikit-learn Pipelines and ColumnTransformer."),
            ("Core algorithms", "Implement linear models, decision trees, random forests, and gradient boosting."),
            ("Model evaluation and tuning", "Evaluate with ROC-AUC, F1, RMSE, cross-validation, and GridSearchCV."),
        ],
    },
    "Scikit-learn": {
        "resource_title": "Scikit-learn Getting Started",
        "resource_url": "https://scikit-learn.org/stable/getting_started.html",
        "topics": [
            ("Estimator API and preprocessing", "Use StandardScaler, OneHotEncoder, and SimpleImputer."),
            ("Pipelines and feature selection", "Chain preprocessing and models cleanly in Pipelines."),
            ("Cross-validation and hyperparameter tuning", "Optimize estimators with StratifiedKFold and RandomizedSearchCV."),
            ("Model persistence and metrics", "Evaluate precision/recall/F1 and serialize models cleanly."),
        ],
    },
    "Deep Learning": {
        "resource_title": "PyTorch Deep Learning Tutorials",
        "resource_url": "https://pytorch.org/tutorials/beginner/basics/intro.html",
        "topics": [
            ("Neural network foundations", "Understand perceptrons, activation functions, loss functions, and backprop."),
            ("Optimization and regularization", "Apply Adam, batch normalization, dropout, and learning rate scheduling."),
            ("Convolutional and sequence models", "Build CNNs for vision and RNN/Transformer blocks for text."),
            ("Training and evaluation workflows", "Monitor validation curves, checkpoints, and inference latency."),
        ],
    },
    "PyTorch": {
        "resource_title": "PyTorch Official Quickstart",
        "resource_url": "https://pytorch.org/tutorials/beginner/basics/quickstart_tutorial.html",
        "topics": [
            ("Tensors and Autograd", "Perform vectorized GPU/CPU tensor operations and automatic differentiation."),
            ("Datasets and DataLoaders", "Create custom Dataset classes and batched DataLoaders."),
            ("Building nn.Module architectures", "Define custom layers, forward passes, and loss objectives."),
            ("Training loop and saving weights", "Implement train/eval loops and export state_dict checkpoints."),
        ],
    },
    "TensorFlow": {
        "resource_title": "TensorFlow Core Tutorials",
        "resource_url": "https://www.tensorflow.org/tutorials",
        "topics": [
            ("Tensors and Keras Sequential API", "Build and compile neural networks using tf.keras."),
            ("tf.data input pipelines", "Stream and preprocess large training datasets efficiently."),
            ("Callbacks and TensorBoard", "Track training metrics and early stopping."),
            ("Model export and serving", "Save SavedModel artifacts for production inference."),
        ],
    },
    "Natural Language Processing": {
        "resource_title": "spaCy 101 — Everything You Need to Know",
        "resource_url": "https://spacy.io/usage/spacy-101",
        "topics": [
            ("Text normalization and tokenization", "Clean text, tokenize, lemmatize, and remove stop words."),
            ("Vector representations (TF-IDF & Embeddings)", "Convert documents to sparse TF-IDF and dense vectors."),
            ("Named entity and phrase extraction", "Extract structured entities and domain phrases with spaCy."),
            ("Text classification and similarity", "Build semantic search and document matching pipelines."),
        ],
    },
    "Transformers": {
        "resource_title": "Hugging Face NLP Course",
        "resource_url": "https://huggingface.co/learn/nlp-course/chapter1/1",
        "topics": [
            ("Self-attention and Transformer architecture", "Understand encoder/decoder blocks and positional encodings."),
            ("Tokenizers and pretrained models", "Load pretrained encoders from Hugging Face Hub."),
            ("Sentence embeddings and semantic search", "Compute dense embeddings with Sentence Transformers and cosine similarity."),
            ("Fine-tuning for downstream tasks", "Adapt pretrained models for classification or retrieval."),
        ],
    },
    "Large Language Models": {
        "resource_title": "Hugging Face Transformers & Prompting Guide",
        "resource_url": "https://huggingface.co/docs/transformers/index",
        "topics": [
            ("LLM fundamentals and tokenization", "Understand context windows, decoding strategies, and embeddings."),
            ("Structured prompting and evaluation", "Design reliable system prompts and output validation schemas."),
            ("Retrieval-Augmented Generation (RAG)", "Combine vector similarity search with grounded LLM generation."),
            ("Latency, cost, and safety guardrails", "Implement evaluation benchmarks and hallucination mitigations."),
        ],
    },
    "FastAPI": {
        "resource_title": "FastAPI Official Tutorial",
        "resource_url": "https://fastapi.tiangolo.com/tutorial/",
        "topics": [
            ("Path operations and Pydantic schemas", "Define typed endpoints, request bodies, and response models."),
            ("Dependency injection and auth", "Implement OAuth2/JWT dependencies and database session injection."),
            ("SQLAlchemy integration", "Connect FastAPI routes cleanly to PostgreSQL via SQLAlchemy."),
            ("Testing with Pytest and TestClient", "Write end-to-end API integration tests."),
        ],
    },
    "React": {
        "resource_title": "React Official Documentation — Learn React",
        "resource_url": "https://react.dev/learn",
        "topics": [
            ("Components, JSX, and Props", "Structure reusable, declarative UI components."),
            ("State and Hooks", "Manage interactive state and side effects with useState and useEffect."),
            ("Routing and API integration", "Connect React Router pages to backend REST APIs with Axios."),
            ("Performance and clean UX states", "Implement loading skeletons, empty states, and error boundaries."),
        ],
    },
    "TypeScript": {
        "resource_title": "TypeScript Handbook",
        "resource_url": "https://www.typescriptlang.org/docs/handbook/intro.html",
        "topics": [
            ("Static types and interfaces", "Model API responses and component props with interfaces and unions."),
            ("Generics and type narrowing", "Write reusable typed helpers and Axios wrappers."),
            ("React with TypeScript", "Type hooks, events, and router parameters cleanly."),
        ],
    },
    "Docker": {
        "resource_title": "Docker Official Getting Started Guide",
        "resource_url": "https://docs.docker.com/get-started/",
        "topics": [
            ("Images and containers", "Understand container isolation, layers, and lifecycle commands."),
            ("Writing clean Dockerfiles", "Containerize Python FastAPI and Node/React services."),
            ("Multi-container apps with Compose", "Orchestrate backend, frontend, and PostgreSQL locally."),
        ],
    },
    "PostgreSQL": {
        "resource_title": "PostgreSQL Official Documentation",
        "resource_url": "https://www.postgresql.org/docs/current/index.html",
        "topics": [
            ("Schemas, constraints, and keys", "Design normalized tables with primary, foreign, and unique constraints."),
            ("Indexing and JSONB", "Optimize query performance and store semi-structured data safely."),
            ("Migrations and backups", "Manage schema evolution with Alembic and pg_dump."),
        ],
    },
    "AWS": {
        "resource_title": "AWS Skill Builder — Cloud Practitioner Essentials",
        "resource_url": "https://explore.skillbuilder.aws/learn",
        "topics": [
            ("Core compute and storage (EC2, S3)", "Deploy web apps and manage object storage securely."),
            ("Managed databases (RDS PostgreSQL)", "Configure backups, security groups, and connection pooling."),
            ("IAM security and serverless", "Apply least-privilege IAM roles and environment secrets."),
        ],
    },
    "Tableau": {
        "resource_title": "Tableau Free Training Videos",
        "resource_url": "https://www.tableau.com/learn/training",
        "topics": [
            ("Connecting data and dimensions/measures", "Import CSV/SQL datasets and understand continuous vs. discrete fields."),
            ("Visual analytics and calculated fields", "Build bar, line, scatter charts, and custom calculations."),
            ("Interactive dashboards and storytelling", "Combine filters, actions, and executive KPI layouts."),
        ],
    },
    "XGBoost": {
        "resource_title": "XGBoost Official Documentation",
        "resource_url": "https://xgboost.readthedocs.io/en/stable/tutorials/index.html",
        "topics": [
            ("Gradient boosting intuition", "Understand additive tree ensembles and loss minimization."),
            ("Regularization and early stopping", "Control overfitting with max_depth, learning_rate, and subsample."),
            ("Feature importance and SHAP", "Interpret tree predictions for stakeholder trust."),
        ],
    },
    "Apache Spark": {
        "resource_title": "Apache Spark PySpark Quickstart",
        "resource_url": "https://spark.apache.org/docs/latest/api/python/getting_started/index.html",
        "topics": [
            ("Spark architecture and DataFrames", "Understand driver/executors, lazy evaluation, and transformations."),
            ("PySpark ETL transformations", "Clean, join, and aggregate large datasets with Spark SQL."),
            ("Performance tuning", "Optimize partitioning, caching, and avoiding wide shuffles."),
        ],
    },
    "Kubernetes": {
        "resource_title": "Kubernetes Official Basics Tutorial",
        "resource_url": "https://kubernetes.io/docs/tutorials/kubernetes-basics/",
        "topics": [
            ("Pods, Deployments, and Services", "Deploy stateless containers and expose cluster services."),
            ("ConfigMaps, Secrets, and Scaling", "Manage runtime configuration and horizontal pod autoscaling."),
            ("Health probes and rollouts", "Configure readiness/liveness probes and zero-downtime updates."),
        ],
    },
}


def _fallback_skill_roadmap(skill_name: str) -> Dict[str, Any]:
    return {
        "resource_title": f"Official Documentation & Structured Guide — {skill_name}",
        "resource_url": f"https://roadmap.sh",
        "topics": [
            (
                f"Introduction to {skill_name}",
                f"Learn core concepts, terminology, and use cases of {skill_name}.",
            ),
            (
                f"Core {skill_name} workflows",
                f"Practice standard syntax, tools, and patterns in {skill_name}.",
            ),
            (
                f"Applied mini-project with {skill_name}",
                f"Build a small portfolio artifact demonstrating {skill_name} proficiency.",
            ),
            (
                f"Best practices and interview prep for {skill_name}",
                f"Review common trade-offs, debugging patterns, and placement questions.",
            ),
        ],
    }


def generate_learning_roadmap(
    db: Session,
    user: User,
    resume_id: int | None = None,
    job_id: int | None = None,
    missing_skills: List[str] | None = None,
    target_role: str | None = None,
) -> LearningRoadmap:
    """Create and persist a personalized learning roadmap from missing skills."""
    resolved_role = (target_role or "").strip()
    skills_to_learn: List[str] = [s.strip() for s in (missing_skills or []) if s.strip()]

    job: Job | None = None
    if job_id is not None:
        job = (
            db.query(Job)
            .options(joinedload(Job.job_skills).joinedload(JobSkill.skill))
            .filter(Job.id == job_id)
            .first()
        )
        if job and not resolved_role:
            resolved_role = job.title

    resume: Resume | None = None
    if resume_id is not None:
        resume = (
            db.query(Resume)
            .filter(Resume.id == resume_id, Resume.user_id == user.id)
            .first()
        )

    if not skills_to_learn and resume is not None and job is not None:
        gap_report = analyze_skill_gaps(db=db, user=user, resume=resume, job=job)
        # Prioritize missing important skills before optional skills
        imp = [s["name"] for s in gap_report["missing_skills"] if s["importance"] == "important"]
        opt = [s["name"] for s in gap_report["missing_skills"] if s["importance"] != "important"]
        skills_to_learn = imp + opt
    elif not skills_to_learn and job is not None:
        skills_to_learn = [js.skill.name for js in job.job_skills if js.skill is not None]

    # Deduplicate while preserving order
    deduped: List[str] = []
    seen = set()
    for sk in skills_to_learn:
        if sk.lower() not in seen:
            seen.add(sk.lower())
            deduped.append(sk)

    if not resolved_role:
        resolved_role = user.target_role or "Target AI / Software Role"

    roadmap = LearningRoadmap(
        user_id=user.id,
        job_id=job.id if job else None,
        resume_id=resume.id if resume else None,
        title=f"Personalized Roadmap for {resolved_role}",
        target_role=resolved_role,
        missing_skills=deduped,
    )
    db.add(roadmap)
    db.flush()

    step_counter = 1
    for skill_name in deduped:
        blueprint = CURATED_SKILL_ROADMAPS.get(skill_name) or _fallback_skill_roadmap(skill_name)
        for topic_title, topic_desc in blueprint["topics"]:
            db.add(
                LearningProgress(
                    roadmap_id=roadmap.id,
                    user_id=user.id,
                    skill_name=skill_name,
                    step_order=step_counter,
                    topic_title=topic_title,
                    topic_description=topic_desc,
                    resource_title=blueprint["resource_title"],
                    resource_url=blueprint["resource_url"],
                    is_completed=False,
                )
            )
            step_counter += 1

    db.add(
        AnalysisHistory(
            user_id=user.id,
            resume_id=resume.id if resume else None,
            job_id=job.id if job else None,
            analysis_type="roadmap_generated",
            summary=(
                f"Generated {step_counter - 1}-step learning roadmap for {resolved_role} "
                f"covering {len(deduped)} skills."
            ),
            metadata_json={"missing_skills": deduped, "total_steps": step_counter - 1},
        )
    )
    db.commit()

    return (
        db.query(LearningRoadmap)
        .options(joinedload(LearningRoadmap.progress_items))
        .filter(LearningRoadmap.id == roadmap.id)
        .first()
    )


def update_roadmap_progress(
    db: Session,
    user: User,
    progress_id: int,
    is_completed: bool,
) -> LearningProgress | None:
    """Toggle completion status on an owned LearningProgress item."""
    item = (
        db.query(LearningProgress)
        .filter(
            LearningProgress.id == progress_id,
            LearningProgress.user_id == user.id,
        )
        .first()
    )
    if not item:
        return None

    item.is_completed = is_completed
    item.completed_at = datetime.now(timezone.utc) if is_completed else None
    db.add(item)
    db.commit()
    db.refresh(item)
    return item
