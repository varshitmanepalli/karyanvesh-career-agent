"""Seed data — 50 realistic job descriptions across 10 tech roles (5 each).

Used by the ATS service to score uploaded resumes.
"""

from __future__ import annotations

from typing import List, TypedDict


class JobSeed(TypedDict):
    title: str
    company: str
    location: str
    description: str
    required_skills: List[str]
    preferred_skills: List[str]
    min_experience_years: int


JOBS_SEED: List[JobSeed] = [
    # ───────────────── Software Engineer (Python/Backend) ─────────────────
    {
        "title": "Senior Backend Engineer",
        "company": "Stripe",
        "location": "Remote (US)",
        "description": (
            "Build and operate high-throughput payment APIs in Python. Own services end-to-end: "
            "design, code review, deployment, on-call. Partner with product on roadmap."
        ),
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "AWS", "REST APIs"],
        "preferred_skills": ["Kafka", "gRPC", "Kubernetes", "OpenTelemetry"],
        "min_experience_years": 5,
    },
    {
        "title": "Backend Engineer, Platform",
        "company": "Notion",
        "location": "San Francisco, CA",
        "description": (
            "Scale Notion's collaborative editing backend. Work with realtime sync, conflict resolution, "
            "and a polyglot persistence layer. Strong fundamentals in concurrency and distributed systems."
        ),
        "required_skills": ["Python", "Django", "PostgreSQL", "Redis", "Distributed Systems"],
        "preferred_skills": ["WebSockets", "CRDTs", "Kafka", "Elasticsearch"],
        "min_experience_years": 4,
    },
    {
        "title": "Software Engineer II — Python",
        "company": "Plaid",
        "location": "New York, NY",
        "description": (
            "Develop microservices that power fintech integrations. Emphasis on reliability, observability, "
            "and clean API design."
        ),
        "required_skills": ["Python", "Flask", "PostgreSQL", "AWS", "Docker", "REST APIs"],
        "preferred_skills": ["Terraform", "Datadog", "Kafka"],
        "min_experience_years": 3,
    },
    {
        "title": "Backend Software Engineer",
        "company": "Anthropic",
        "location": "San Francisco, CA",
        "description": (
            "Build serving infrastructure for large language models. Performance-critical Python with a "
            "focus on latency, throughput, and safety."
        ),
        "required_skills": ["Python", "FastAPI", "PyTorch", "AWS", "Docker"],
        "preferred_skills": ["CUDA", "Rust", "Kubernetes", "vLLM"],
        "min_experience_years": 4,
    },
    {
        "title": "Python Backend Engineer",
        "company": "Mercury",
        "location": "Remote",
        "description": (
            "Ship customer-facing banking features. Comfortable across the stack — Python services, "
            "Postgres schema design, and queue workers."
        ),
        "required_skills": ["Python", "PostgreSQL", "SQLAlchemy", "REST APIs", "Docker"],
        "preferred_skills": ["Haskell", "Kafka", "GraphQL"],
        "min_experience_years": 3,
    },

    # ───────────────── Frontend Engineer (React/Next.js) ─────────────────
    {
        "title": "Senior Frontend Engineer",
        "company": "Vercel",
        "location": "Remote",
        "description": (
            "Build the next generation of the Vercel dashboard with Next.js 15 and React Server Components. "
            "Care deeply about DX, performance, and accessibility."
        ),
        "required_skills": ["React", "Next.js", "TypeScript", "Tailwind CSS", "HTML", "CSS"],
        "preferred_skills": ["Turbopack", "tRPC", "GraphQL", "Playwright"],
        "min_experience_years": 5,
    },
    {
        "title": "Frontend Engineer",
        "company": "Linear",
        "location": "Remote",
        "description": (
            "Craft the Linear web app — pixel-perfect, fast, keyboard-first. Strong React + TypeScript "
            "skills, animation chops a plus."
        ),
        "required_skills": ["React", "TypeScript", "CSS", "HTML"],
        "preferred_skills": ["Framer Motion", "GraphQL", "Vite", "Storybook"],
        "min_experience_years": 4,
    },
    {
        "title": "Full-stack Leaning Frontend",
        "company": "Retool",
        "location": "San Francisco, CA",
        "description": (
            "Build new low-code primitives. Comfortable in the React component model and not afraid to "
            "drop into Node or Go when needed."
        ),
        "required_skills": ["React", "TypeScript", "JavaScript", "Node.js", "REST APIs"],
        "preferred_skills": ["Go", "Webpack", "Cypress"],
        "min_experience_years": 3,
    },
    {
        "title": "Frontend Engineer, Growth",
        "company": "Ramp",
        "location": "New York, NY",
        "description": (
            "Own marketing site and sign-up funnel in Next.js. A/B test new flows, optimize Core Web Vitals."
        ),
        "required_skills": ["Next.js", "React", "TypeScript", "Tailwind CSS"],
        "preferred_skills": ["A/B Testing", "Segment", "Vercel"],
        "min_experience_years": 3,
    },
    {
        "title": "React Engineer",
        "company": "Figma",
        "location": "San Francisco, CA",
        "description": (
            "Build collaborative features in Figma's web app. Work alongside designers and platform "
            "engineers on the rendering pipeline."
        ),
        "required_skills": ["React", "TypeScript", "JavaScript", "HTML", "CSS"],
        "preferred_skills": ["WebGL", "Canvas API", "Rust"],
        "min_experience_years": 4,
    },

    # ───────────────── Data Scientist ─────────────────
    {
        "title": "Senior Data Scientist",
        "company": "Airbnb",
        "location": "San Francisco, CA",
        "description": (
            "Drive growth experimentation. Design A/B tests, build causal inference models, partner "
            "with product on roadmap. Strong stats and SQL chops required."
        ),
        "required_skills": ["Python", "SQL", "Statistics", "A/B Testing", "Pandas", "scikit-learn"],
        "preferred_skills": ["Spark", "R", "Causal Inference", "Looker"],
        "min_experience_years": 5,
    },
    {
        "title": "Data Scientist, Product",
        "company": "DoorDash",
        "location": "New York, NY",
        "description": (
            "Analyze marketplace dynamics — courier supply, customer demand, pricing. Build models that "
            "ship to production."
        ),
        "required_skills": ["Python", "SQL", "Statistics", "Machine Learning", "Pandas"],
        "preferred_skills": ["Snowflake", "dbt", "Airflow"],
        "min_experience_years": 3,
    },
    {
        "title": "Data Scientist",
        "company": "Spotify",
        "location": "Remote (EU)",
        "description": (
            "Help shape recommendation strategy. Combine experimentation with offline modeling."
        ),
        "required_skills": ["Python", "SQL", "scikit-learn", "Pandas", "Statistics"],
        "preferred_skills": ["TensorFlow", "Spark", "Scala"],
        "min_experience_years": 4,
    },
    {
        "title": "Applied Data Scientist",
        "company": "Instacart",
        "location": "Remote",
        "description": (
            "Build models that improve fulfillment efficiency. End-to-end ownership from data exploration "
            "to deployed model."
        ),
        "required_skills": ["Python", "SQL", "Machine Learning", "Statistics", "Pandas"],
        "preferred_skills": ["PyTorch", "MLflow", "Snowflake"],
        "min_experience_years": 4,
    },
    {
        "title": "Junior Data Scientist",
        "company": "Brex",
        "location": "San Francisco, CA",
        "description": (
            "Support the finance team with analytics. Build dashboards, run experiments, and produce "
            "weekly insight memos."
        ),
        "required_skills": ["Python", "SQL", "Pandas", "Statistics"],
        "preferred_skills": ["Looker", "dbt", "Tableau"],
        "min_experience_years": 1,
    },

    # ───────────────── ML Engineer ─────────────────
    {
        "title": "Staff ML Engineer",
        "company": "OpenAI",
        "location": "San Francisco, CA",
        "description": (
            "Lead training infrastructure work for foundation models. Deep PyTorch and distributed "
            "training experience required."
        ),
        "required_skills": ["Python", "PyTorch", "CUDA", "Distributed Training", "Linux"],
        "preferred_skills": ["JAX", "Triton", "Ray", "Kubernetes"],
        "min_experience_years": 7,
    },
    {
        "title": "ML Engineer, Recommendations",
        "company": "TikTok",
        "location": "Los Angeles, CA",
        "description": (
            "Build large-scale recommendation models. Work on data pipelines, training, and online serving."
        ),
        "required_skills": ["Python", "PyTorch", "TensorFlow", "SQL", "Spark"],
        "preferred_skills": ["Ray", "Kubernetes", "Feast"],
        "min_experience_years": 4,
    },
    {
        "title": "Machine Learning Engineer",
        "company": "Cruise",
        "location": "San Francisco, CA",
        "description": (
            "Train perception and prediction models for autonomous vehicles. Strong CV background."
        ),
        "required_skills": ["Python", "PyTorch", "Computer Vision", "CUDA"],
        "preferred_skills": ["C++", "ROS", "TensorRT"],
        "min_experience_years": 5,
    },
    {
        "title": "Applied ML Engineer",
        "company": "Klarna",
        "location": "Stockholm",
        "description": (
            "Build credit and fraud models that run in production. Lifecycle from feature engineering "
            "to monitoring."
        ),
        "required_skills": ["Python", "scikit-learn", "SQL", "Machine Learning"],
        "preferred_skills": ["XGBoost", "MLflow", "AWS SageMaker"],
        "min_experience_years": 3,
    },
    {
        "title": "LLM Engineer",
        "company": "Cohere",
        "location": "Toronto, Canada",
        "description": (
            "Fine-tune and evaluate LLMs. Build evals, run experiments, ship models. RAG experience a plus."
        ),
        "required_skills": ["Python", "PyTorch", "LLMs", "Transformers", "Hugging Face"],
        "preferred_skills": ["LangChain", "Vector Databases", "vLLM"],
        "min_experience_years": 3,
    },

    # ───────────────── DevOps / SRE Engineer ─────────────────
    {
        "title": "Senior SRE",
        "company": "Cloudflare",
        "location": "Remote",
        "description": (
            "Operate global edge infrastructure. Comfortable debugging in Linux, Go, and at 3am."
        ),
        "required_skills": ["Linux", "Kubernetes", "Terraform", "Go", "Prometheus", "Grafana"],
        "preferred_skills": ["BPF", "Rust", "Anycast", "Envoy"],
        "min_experience_years": 5,
    },
    {
        "title": "DevOps Engineer",
        "company": "GitLab",
        "location": "Remote",
        "description": (
            "Improve CI/CD pipelines and developer experience. IaC mindset throughout."
        ),
        "required_skills": ["Kubernetes", "Terraform", "AWS", "Docker", "CI/CD", "Linux"],
        "preferred_skills": ["GitLab CI", "Helm", "Ansible"],
        "min_experience_years": 3,
    },
    {
        "title": "Site Reliability Engineer",
        "company": "Datadog",
        "location": "New York, NY",
        "description": (
            "Keep Datadog Datadog. Capacity planning, incident response, reliability engineering."
        ),
        "required_skills": ["Python", "Go", "Kubernetes", "AWS", "Prometheus", "Linux"],
        "preferred_skills": ["Kafka", "Elasticsearch", "Cassandra"],
        "min_experience_years": 4,
    },
    {
        "title": "Platform Engineer",
        "company": "HashiCorp",
        "location": "Remote",
        "description": (
            "Build internal platform tools used by 500+ engineers. Terraform, Vault, and Consul are the "
            "daily currency."
        ),
        "required_skills": ["Terraform", "Go", "AWS", "GCP", "Kubernetes"],
        "preferred_skills": ["Vault", "Consul", "Nomad"],
        "min_experience_years": 4,
    },
    {
        "title": "DevOps Engineer, Junior",
        "company": "Hugging Face",
        "location": "Remote",
        "description": (
            "Support model hub infra. Containers, IaC, and a willingness to learn."
        ),
        "required_skills": ["Docker", "Linux", "Python", "AWS"],
        "preferred_skills": ["Kubernetes", "Terraform", "Hugging Face Hub"],
        "min_experience_years": 1,
    },

    # ───────────────── Product Manager ─────────────────
    {
        "title": "Senior Product Manager, Platform",
        "company": "Shopify",
        "location": "Remote",
        "description": (
            "Define platform APIs that thousands of merchants rely on. Strong technical instincts and "
            "data fluency required."
        ),
        "required_skills": ["Product Management", "SQL", "Roadmapping", "Stakeholder Management"],
        "preferred_skills": ["APIs", "GraphQL", "Analytics"],
        "min_experience_years": 6,
    },
    {
        "title": "Product Manager, AI",
        "company": "Notion",
        "location": "San Francisco, CA",
        "description": (
            "Own the AI feature surface. Partner with research, design, and engineering to ship."
        ),
        "required_skills": ["Product Management", "AI/ML", "User Research", "Roadmapping"],
        "preferred_skills": ["LLMs", "SQL", "Prototyping"],
        "min_experience_years": 4,
    },
    {
        "title": "Associate Product Manager",
        "company": "Atlassian",
        "location": "Sydney, Australia",
        "description": (
            "Rotational APM program — learn the craft across Jira, Confluence, and Trello."
        ),
        "required_skills": ["Product Management", "Communication", "Analytics"],
        "preferred_skills": ["SQL", "Figma"],
        "min_experience_years": 1,
    },
    {
        "title": "Group Product Manager",
        "company": "Asana",
        "location": "San Francisco, CA",
        "description": (
            "Lead a pod of PMs across enterprise features. Coaching + strategy + execution."
        ),
        "required_skills": ["Product Management", "Leadership", "Strategy", "Roadmapping"],
        "preferred_skills": ["B2B SaaS", "Pricing"],
        "min_experience_years": 8,
    },
    {
        "title": "Product Manager, Growth",
        "company": "Duolingo",
        "location": "Pittsburgh, PA",
        "description": (
            "Drive activation and retention experiments. Heavy data orientation."
        ),
        "required_skills": ["Product Management", "A/B Testing", "SQL", "Analytics"],
        "preferred_skills": ["Mobile", "Mixpanel"],
        "min_experience_years": 3,
    },

    # ───────────────── Full Stack Engineer ─────────────────
    {
        "title": "Senior Full-stack Engineer",
        "company": "Webflow",
        "location": "Remote",
        "description": (
            "Build editor features end-to-end. Comfortable swinging between React/TypeScript and Node services."
        ),
        "required_skills": ["React", "TypeScript", "Node.js", "PostgreSQL", "MongoDB"],
        "preferred_skills": ["GraphQL", "Redis", "AWS"],
        "min_experience_years": 5,
    },
    {
        "title": "Full Stack Engineer",
        "company": "Replit",
        "location": "Remote",
        "description": (
            "Ship features across Replit's editor and runtime. TypeScript everywhere, Go on the backend."
        ),
        "required_skills": ["TypeScript", "React", "Node.js", "Go", "PostgreSQL"],
        "preferred_skills": ["Next.js", "Redis", "Kubernetes"],
        "min_experience_years": 3,
    },
    {
        "title": "Full Stack Engineer, Early Career",
        "company": "Linear",
        "location": "Remote",
        "description": (
            "Pair with senior engineers on cross-stack features. Generalist mindset valued."
        ),
        "required_skills": ["React", "TypeScript", "Node.js", "PostgreSQL"],
        "preferred_skills": ["GraphQL", "Rust"],
        "min_experience_years": 2,
    },
    {
        "title": "Full Stack Engineer, Platform",
        "company": "PlanetScale",
        "location": "Remote",
        "description": (
            "Build dashboard and CLI tooling on top of Vitess. Care about developer experience."
        ),
        "required_skills": ["React", "Next.js", "TypeScript", "Go", "MySQL"],
        "preferred_skills": ["Vitess", "Redis", "Kubernetes"],
        "min_experience_years": 4,
    },
    {
        "title": "Staff Full-stack Engineer",
        "company": "Vercel",
        "location": "Remote",
        "description": (
            "Architect and lead full-stack initiatives. Mentor a team of 4 engineers."
        ),
        "required_skills": ["React", "Next.js", "Node.js", "TypeScript", "PostgreSQL", "Leadership"],
        "preferred_skills": ["GraphQL", "tRPC", "Redis"],
        "min_experience_years": 7,
    },

    # ───────────────── Cloud Architect ─────────────────
    {
        "title": "Principal Cloud Architect",
        "company": "Snowflake",
        "location": "Remote",
        "description": (
            "Design multi-region cloud architectures for Fortune 500 customers. Deep AWS + GCP."
        ),
        "required_skills": ["AWS", "GCP", "Azure", "Kubernetes", "Terraform", "Architecture"],
        "preferred_skills": ["Snowflake", "Data Lakes", "Compliance"],
        "min_experience_years": 10,
    },
    {
        "title": "Senior Cloud Architect",
        "company": "Confluent",
        "location": "Remote",
        "description": (
            "Architect streaming platforms on Kafka. Customer-facing role with deep technical expectations."
        ),
        "required_skills": ["AWS", "GCP", "Kafka", "Kubernetes", "Terraform"],
        "preferred_skills": ["Flink", "ksqlDB", "Schema Registry"],
        "min_experience_years": 8,
    },
    {
        "title": "Cloud Solutions Architect",
        "company": "MongoDB",
        "location": "Remote",
        "description": (
            "Help enterprise customers design MongoDB Atlas deployments. Strong cloud + data background."
        ),
        "required_skills": ["AWS", "Azure", "MongoDB", "Architecture", "Terraform"],
        "preferred_skills": ["Atlas", "GCP", "Kafka"],
        "min_experience_years": 6,
    },
    {
        "title": "Cloud Architect, FinServ",
        "company": "Stripe",
        "location": "Remote",
        "description": (
            "Lead cloud architecture for payment platform expansion in EMEA. PCI-DSS familiarity required."
        ),
        "required_skills": ["AWS", "Terraform", "Kubernetes", "Compliance", "Architecture"],
        "preferred_skills": ["PCI-DSS", "HashiCorp Vault", "Service Mesh"],
        "min_experience_years": 8,
    },
    {
        "title": "Associate Cloud Architect",
        "company": "Databricks",
        "location": "San Francisco, CA",
        "description": (
            "Work with senior architects on customer deployments. Bring AWS or Azure depth."
        ),
        "required_skills": ["AWS", "Azure", "Python", "Terraform"],
        "preferred_skills": ["Databricks", "Spark", "Delta Lake"],
        "min_experience_years": 3,
    },

    # ───────────────── Security Engineer ─────────────────
    {
        "title": "Senior Security Engineer",
        "company": "1Password",
        "location": "Remote",
        "description": (
            "Defend the world's most password-rich attack surface. Threat modeling, secure SDLC, "
            "incident response."
        ),
        "required_skills": ["Security", "Python", "Linux", "Cryptography", "Threat Modeling"],
        "preferred_skills": ["Rust", "Go", "AWS Security"],
        "min_experience_years": 5,
    },
    {
        "title": "Application Security Engineer",
        "company": "Okta",
        "location": "Remote",
        "description": (
            "Run pen tests, build secure-by-default frameworks, and partner with product teams."
        ),
        "required_skills": ["Security", "Pentesting", "OWASP", "Python", "JavaScript"],
        "preferred_skills": ["Burp Suite", "SAST", "DAST"],
        "min_experience_years": 4,
    },
    {
        "title": "Cloud Security Engineer",
        "company": "Coinbase",
        "location": "Remote",
        "description": (
            "Secure cloud infrastructure across AWS. Build automated guardrails."
        ),
        "required_skills": ["AWS Security", "Terraform", "Python", "Kubernetes"],
        "preferred_skills": ["IAM", "Falco", "OPA"],
        "min_experience_years": 4,
    },
    {
        "title": "Security Engineer — Detection & Response",
        "company": "Dropbox",
        "location": "Remote",
        "description": (
            "Build detection content, run IR exercises, and harden the SOC."
        ),
        "required_skills": ["Security", "Python", "SIEM", "Incident Response", "Linux"],
        "preferred_skills": ["Splunk", "Sigma", "MITRE ATT&CK"],
        "min_experience_years": 4,
    },
    {
        "title": "Junior Security Engineer",
        "company": "Twilio",
        "location": "Remote",
        "description": (
            "Triage vulnerabilities, automate compliance checks, and learn from senior engineers."
        ),
        "required_skills": ["Security", "Python", "Linux", "OWASP"],
        "preferred_skills": ["AWS", "Scripting"],
        "min_experience_years": 1,
    },

    # ───────────────── Data Engineer ─────────────────
    {
        "title": "Senior Data Engineer",
        "company": "Airbnb",
        "location": "San Francisco, CA",
        "description": (
            "Own batch and streaming pipelines that feed all of Airbnb analytics. Spark + Airflow daily."
        ),
        "required_skills": ["Python", "SQL", "Spark", "Airflow", "AWS", "Data Modeling"],
        "preferred_skills": ["dbt", "Snowflake", "Kafka", "Delta Lake"],
        "min_experience_years": 5,
    },
    {
        "title": "Data Engineer",
        "company": "Reddit",
        "location": "Remote",
        "description": (
            "Build pipelines for ML training data. dbt + Snowflake + Airflow stack."
        ),
        "required_skills": ["Python", "SQL", "dbt", "Snowflake", "Airflow"],
        "preferred_skills": ["Spark", "Kafka", "AWS"],
        "min_experience_years": 3,
    },
    {
        "title": "Analytics Engineer",
        "company": "Notion",
        "location": "Remote",
        "description": (
            "Bridge data engineering and analytics. Model the warehouse so PMs love it."
        ),
        "required_skills": ["SQL", "dbt", "Python", "Data Modeling"],
        "preferred_skills": ["Snowflake", "Looker", "Mode"],
        "min_experience_years": 3,
    },
    {
        "title": "Staff Data Engineer",
        "company": "Lyft",
        "location": "San Francisco, CA",
        "description": (
            "Lead architecture for the marketplace data platform. Streaming first, batch where needed."
        ),
        "required_skills": ["Python", "Scala", "Spark", "Kafka", "AWS", "SQL"],
        "preferred_skills": ["Flink", "Airflow", "Pinot"],
        "min_experience_years": 8,
    },
    {
        "title": "Data Engineer, Junior",
        "company": "Robinhood",
        "location": "Menlo Park, CA",
        "description": (
            "Support pipelines and ad-hoc data requests. SQL fluency required, Python a strong plus."
        ),
        "required_skills": ["SQL", "Python", "Airflow"],
        "preferred_skills": ["dbt", "Snowflake", "Spark"],
        "min_experience_years": 1,
    },
]


assert len(JOBS_SEED) == 50, f"Expected 50 seeded JDs, got {len(JOBS_SEED)}"
