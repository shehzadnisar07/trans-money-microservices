import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        
        # Omit header and footer on cover page
        if self._pageNumber > 1:
            # Header
            self.drawString(54, 11 * inch - 36, "TransMoney — Complete Project & Architecture Specification")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(54, 11 * inch - 42, 8.5 * inch - 54, 11 * inch - 42)
            
            # Footer
            page_text = f"Page {self._pageNumber} of {page_count}"
            self.drawRightString(8.5 * inch - 54, 36, page_text)
            self.drawString(54, 36, "CONFIDENTIAL & PROPRIETARY — REFERENCE ARCHITECTURE")
            self.line(54, 46, 8.5 * inch - 54, 46)
            
        self.restoreState()

def build_pdf(filename="docs/TransMoney_Complete_Project_Specification.pdf"):
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom Color Palette
    PRIMARY = colors.HexColor("#0F172A")    # Deep Slate
    SECONDARY = colors.HexColor("#1E3A8A")  # Corporate Blue
    ACCENT = colors.HexColor("#2563EB")     # Bright Accent
    TEXT_COLOR = colors.HexColor("#334155") # Charcoal Text
    BG_LIGHT = colors.HexColor("#F8FAFC")   # Light gray background
    BORDER_COLOR = colors.HexColor("#E2E8F0")

    # Typography Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=26,
        leading=32,
        textColor=PRIMARY,
        spaceAfter=10
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=13,
        leading=18,
        textColor=SECONDARY,
        spaceAfter=20
    )

    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=PRIMARY,
        spaceBefore=16,
        spaceAfter=8,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=SECONDARY,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=14,
        textColor=TEXT_COLOR,
        spaceAfter=8
    )

    bullet_style = ParagraphStyle(
        'BulletStyle',
        parent=body_style,
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=4
    )

    code_style = ParagraphStyle(
        'CodeStyle',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#0F172A")
    )

    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.white
    )

    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=TEXT_COLOR
    )

    callout_style = ParagraphStyle(
        'CalloutText',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1E293B")
    )

    story = []

    # =========================================================================
    # COVER / HEADER
    # =========================================================================
    story.append(Spacer(1, 15))
    story.append(Paragraph("TransMoney 💸", title_style))
    story.append(Paragraph("Distributed, Event-Driven Digital Banking & Wallet Microservices Platform", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=ACCENT, spaceBefore=0, spaceAfter=15))

    meta_table_data = [
        [Paragraph("<b>Document Version:</b> 1.0.0", table_cell_style), Paragraph("<b>Target Environment:</b> Production / Cloud", table_cell_style)],
        [Paragraph("<b>Architecture Pattern:</b> Event-Driven Microservices", table_cell_style), Paragraph("<b>Backend Stack:</b> Java 21, Spring Boot 4.x, Spring Cloud Gateway", table_cell_style)],
        [Paragraph("<b>Message Broker:</b> Apache Kafka", table_cell_style), Paragraph("<b>Data Stores:</b> MySQL (Database-per-service), Redis 7", table_cell_style)],
        [Paragraph("<b>Frontend Client:</b> React 19, TypeScript, Vite, TailwindCSS", table_cell_style), Paragraph("<b>Security:</b> JWT, Rate Limiting, Pessimistic Row Locking", table_cell_style)]
    ]
    meta_table = Table(meta_table_data, colWidths=[240, 264])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 15))

    # =========================================================================
    # 1. EXECUTIVE SUMMARY & PROBLEM STATEMENT
    # =========================================================================
    story.append(Paragraph("1. Executive Summary & Problem Statement", h1_style))
    story.append(Paragraph(
        "<b>TransMoney</b> is an enterprise-grade digital banking and payment processing reference platform designed to simulate modern retail banking operations: user onboarding, multi-currency account management, high-volume real-time ledger balance calculations, and peer-to-peer (P2P) fund transfers.",
        body_style
    ))
    story.append(Paragraph(
        "<b>The Core Problem Solved:</b> Traditional monolithic banking architectures suffer from critical scaling bottlenecks when high-throughput read paths (such as balance inquiries) collide with long-running write paths (such as multi-point fraud scoring and regulatory event auditing). By decoupling transaction intake from asynchronous risk evaluation and settlement via Apache Kafka, TransMoney ensures immediate transaction acknowledgment while guaranteeing strict ACID consistency across account balances using pessimistic database locking.",
        body_style
    ))

    # =========================================================================
    # 2. SYSTEM ARCHITECTURE & MICROSERVICES TOPOLOGY
    # =========================================================================
    story.append(Paragraph("2. System Architecture & Component Responsibilities", h1_style))
    story.append(Paragraph(
        "The backend follows the <b>Database-Per-Service</b> pattern to ensure complete domain autonomy. All inbound external traffic flows through an API Gateway, which handles rate limiting, authentication filtering, and downstream routing.",
        body_style
    ))

    services_data = [
        [Paragraph("Service Name", table_header_style), Paragraph("Port", table_header_style), Paragraph("Primary Tech Stack", table_header_style), Paragraph("Domain Responsibilities", table_header_style)],
        [
            Paragraph("<b>API Gateway</b>", table_cell_style),
            Paragraph("8080", table_cell_style),
            Paragraph("Spring Cloud Gateway, WebFlux, Redis", table_cell_style),
            Paragraph("Reverse proxy routing, JWT signature verification, Redis token-bucket rate limiting (10 req/s, 20 burst), CORS enforcement.", table_cell_style)
        ],
        [
            Paragraph("<b>Auth Service</b>", table_cell_style),
            Paragraph("8086", table_cell_style),
            Paragraph("Spring Boot, Spring Security, MySQL", table_cell_style),
            Paragraph("User registration, BCrypt password hashing, JWT token issuance, profile lookups.", table_cell_style)
        ],
        [
            Paragraph("<b>Account Service</b>", table_cell_style),
            Paragraph("8081", table_cell_style),
            Paragraph("Spring Boot, JPA/Hibernate, MySQL", table_cell_style),
            Paragraph("Account creation, real-time balance inquiries, pessimistic row-lock debit/credit balance mutation, internal token validation.", table_cell_style)
        ],
        [
            Paragraph("<b>Transaction Service</b>", table_cell_style),
            Paragraph("8082", table_cell_style),
            Paragraph("Spring Boot, Kafka Producer, Redis, MySQL", table_cell_style),
            Paragraph("Transfer orchestration, Idempotency-Key validation, Redis-backed OTP step-up authentication, Kafka event publication.", table_cell_style)
        ],
        [
            Paragraph("<b>Fraud Detection</b>", table_cell_style),
            Paragraph("8084", table_cell_style),
            Paragraph("Spring Boot, Kafka Streams/Consumer, Redis", table_cell_style),
            Paragraph("Asynchronous event consumption (`transaction.created`), velocity checks (max 5 tx/min), anomalous amount heuristic detection.", table_cell_style)
        ],
        [
            Paragraph("<b>Notification Service</b>", table_cell_style),
            Paragraph("8085", table_cell_style),
            Paragraph("Spring Boot, Kafka Consumer", table_cell_style),
            Paragraph("Subscribes to transfer events and fraud alerts, mock SMS/Email dispatcher, customer notification history logging.", table_cell_style)
        ],
        [
            Paragraph("<b>Frontend Web Client</b>", table_cell_style),
            Paragraph("5173", table_cell_style),
            Paragraph("React 19, TypeScript, Vite, Tailwind", table_cell_style),
            Paragraph("Responsive customer portal: authentication, real-time dashboard, transfer initiation wizard, OTP modal, transaction history.", table_cell_style)
        ]
    ]

    services_table = Table(services_data, colWidths=[95, 35, 140, 234])
    services_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), SECONDARY),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(services_table)
    story.append(Spacer(1, 10))

    # =========================================================================
    # 3. END-TO-END MONEY TRANSFER LIFECYCLE
    # =========================================================================
    story.append(Paragraph("3. End-to-End Money Transfer Lifecycle & State Machine", h1_style))
    story.append(Paragraph(
        "Financial transfers require extreme precision. TransMoney implements a resilient multi-stage transfer protocol featuring idempotency, two-phase balance deduction, and asynchronous settlement:",
        body_style
    ))

    transfer_steps = [
        "<b>Phase 1: Ingestion & Idempotency:</b> Client POSTs `/api/v1/transactions/transfer` with header <code>Idempotency-Key</code>. The Transaction Service checks Redis. If the key was processed within the TTL window, the cached response is returned immediately to prevent duplicate debit.",
        "<b>Phase 2: Sender Balance Debit (Pessimistic Locking):</b> Transaction Service invokes Account Service. A database transaction executes <code>SELECT ... FOR UPDATE</code> on the sender's account. If balance is sufficient, funds are debited immediately and locked in <code>PENDING</code> status.",
        "<b>Phase 3: Redis OTP Step-up Authentication:</b> If the transfer amount exceeds standard threshold, a 6-digit OTP is generated, salted, and stored in Redis with a 5-minute TTL. The transfer status enters <code>WAITING_OTP</code> until validated.",
        "<b>Phase 4: Kafka Event Dispatch (`transaction.created`):</b> Upon OTP validation, an event payload is published to the <code>banking.transactions</code> Kafka topic containing transaction ID, sender/receiver account numbers, timestamp, and amount.",
        "<b>Phase 5: Asynchronous Fraud Heuristic Scoring:</b> Fraud Detection Service consumes the event in real-time. It validates transaction velocity against Redis sliding windows and evaluates risk scores. If flagged, a compensating transaction event is dispatched to refund the sender.",
        "<b>Phase 6: Beneficiary Settlement:</b> Account Service settles funds into the receiver's account with atomic credit. Transaction state updates to <code>SETTLED</code>.",
        "<b>Phase 7: Multi-channel Notification:</b> Notification Service catches the completion event and logs customer notification dispatch."
    ]

    for step in transfer_steps:
        story.append(Paragraph(f"• {step}", bullet_style))

    story.append(Spacer(1, 10))

    # =========================================================================
    # 4. DISTRIBUTED DATA INTEGRITY & CONCURRENCY
    # =========================================================================
    story.append(Paragraph("4. Concurrency, Double-Spending & Data Integrity", h1_style))
    story.append(Paragraph(
        "Preventing the <b>Double-Spending Problem</b> in distributed systems is paramount. TransMoney employs three layers of defense:",
        body_style
    ))

    data_integrity_data = [
        [Paragraph("Mechanism", table_header_style), Paragraph("Layer", table_header_style), Paragraph("Technical Implementation", table_header_style)],
        [
            Paragraph("<b>Pessimistic Row Lock</b>", table_cell_style),
            Paragraph("Database / JPA", table_cell_style),
            Paragraph("<code>LockModeType.PESSIMISTIC_WRITE</code> ensures that concurrent transfer requests on the same account block at the MySQL row level, eliminating race conditions during balance deduction.", table_cell_style)
        ],
        [
            Paragraph("<b>Idempotency Filters</b>", table_cell_style),
            Paragraph("API Layer / Redis", table_cell_style),
            Paragraph("UUIDv4 tokens passed in HTTP headers cache atomic transaction results for 24 hours, safely permitting network retries without duplicate debits.", table_cell_style)
        ],
        [
            Paragraph("<b>Compensating Transactions (Saga)</b>", table_cell_style),
            Paragraph("Kafka Event Bus", table_cell_style),
            Paragraph("If downstream fraud scoring rejects an in-flight transfer, a compensating credit event executes to restore the sender's debited ledger balance.", table_cell_style)
        ]
    ]

    integrity_table = Table(data_integrity_data, colWidths=[130, 95, 279])
    integrity_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), SECONDARY),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(integrity_table)
    story.append(Spacer(1, 10))

    # =========================================================================
    # 5. SECURITY ARCHITECTURE & THREAT MITIGATION
    # =========================================================================
    story.append(Paragraph("5. Security Architecture & Threat Mitigation", h1_style))
    story.append(Paragraph(
        "Security is implemented in depth across boundary, transport, and internal inter-service communication layers:",
        body_style
    ))

    sec_points = [
        "<b>Stateless JWT Authentication:</b> Tokens are signed using HMAC-SHA256 with asymmetric secret sharing between API Gateway and Auth Service. Expiration is strictly enforced.",
        "<b>Edge Rate Limiting:</b> Redis Token Bucket filters protect endpoints against credential stuffing and DoS attacks (configured for 10 requests/sec with burst capacity of 20).",
        "<b>Internal Service-to-Service Tokens:</b> Microservices communicate behind private network boundaries. Sensitive endpoints (e.g. <code>/api/v1/accounts/*/deduct</code>) require header <code>X-Internal-Service-Token</code> and reject unauthenticated ingress directly from the internet.",
        "<b>Credential Sanitization:</b> Passwords are protected using BCrypt key-derivation functions with salt rounds. Raw passwords are never persisted or logged."
    ]
    for p in sec_points:
        story.append(Paragraph(f"• {p}", bullet_style))

    story.append(Spacer(1, 10))

    # =========================================================================
    # 6. REST API SPECIFICATION SUMMARY
    # =========================================================================
    story.append(Paragraph("6. Core REST API Contract Summary", h1_style))
    
    api_data = [
        [Paragraph("HTTP Method & Route", table_header_style), Paragraph("Microservice", table_header_style), Paragraph("Auth", table_header_style), Paragraph("Description & Status Codes", table_header_style)],
        [Paragraph("POST /api/v1/auth/register", code_style), Paragraph("Auth Service", table_cell_style), Paragraph("Public", table_cell_style), Paragraph("Register new customer (201 Created, 400 Bad Request, 409 Conflict).", table_cell_style)],
        [Paragraph("POST /api/v1/auth/login", code_style), Paragraph("Auth Service", table_cell_style), Paragraph("Public", table_cell_style), Paragraph("Authenticate credentials and return JWT bearer token (200 OK, 401 Unauthorized).", table_cell_style)],
        [Paragraph("GET /api/v1/accounts/me", code_style), Paragraph("Account Service", table_cell_style), Paragraph("JWT", table_cell_style), Paragraph("Retrieve customer accounts and active balances (200 OK, 404 Not Found).", table_cell_style)],
        [Paragraph("POST /api/v1/transactions/transfer", code_style), Paragraph("Transaction Service", table_cell_style), Paragraph("JWT", table_cell_style), Paragraph("Initiate funds transfer; requires Idempotency-Key (202 Accepted, 400, 422).", table_cell_style)],
        [Paragraph("POST /api/v1/transactions/{id}/verify-otp", code_style), Paragraph("Transaction Service", table_cell_style), Paragraph("JWT", table_cell_style), Paragraph("Verify 6-digit Redis OTP to release pending transaction (200 OK, 400 Invalid OTP).", table_cell_style)],
        [Paragraph("GET /api/v1/transactions/history", code_style), Paragraph("Transaction Service", table_cell_style), Paragraph("JWT", table_cell_style), Paragraph("Paginated ledger statement of debit/credit entries (200 OK).", table_cell_style)],
    ]

    api_table = Table(api_data, colWidths=[150, 85, 45, 224])
    api_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), SECONDARY),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(api_table)
    story.append(Spacer(1, 10))

    # =========================================================================
    # 7. PRODUCTION DEPLOYMENT & DEVOPS TOPOLOGY
    # =========================================================================
    story.append(Paragraph("7. Cloud Deployment & DevOps Architecture", h1_style))
    story.append(Paragraph(
        "The system is designed for high-availability cloud deployment balancing cost-efficiency with enterprise performance:",
        body_style
    ))

    deploy_data = [
        [Paragraph("Tier", table_header_style), Paragraph("Provider", table_header_style), Paragraph("Resource Allocation", table_header_style), Paragraph("Operational Function", table_header_style)],
        [
            Paragraph("<b>Edge / Frontend</b>", table_cell_style),
            Paragraph("Vercel Edge Network", table_cell_style),
            Paragraph("Global Serverless CDN", table_cell_style),
            Paragraph("Hosts React 19 SPA. Handles SSL termination and acts as reverse-proxy edge forwarder.", table_cell_style)
        ],
        [
            Paragraph("<b>Backend Cluster</b>", table_cell_style),
            Paragraph("Oracle Cloud Always Free", table_cell_style),
            Paragraph("4 Ampere OCPUs, 24 GB RAM", table_cell_style),
            Paragraph("Runs all 6 Spring Boot JAR microservices and Docker containers with host-level networking.", table_cell_style)
        ],
        [
            Paragraph("<b>Event Broker</b>", table_cell_style),
            Paragraph("Docker / Kafka 7.5", table_cell_style),
            Paragraph("Dedicated Topic Partitions", table_cell_style),
            Paragraph("Asynchronous event bus handling <code>banking.transactions</code> and <code>banking.fraud</code> streams.", table_cell_style)
        ],
        [
            Paragraph("<b>Storage & Cache</b>", table_cell_style),
            Paragraph("MySQL 8.0 & Redis 7.0", table_cell_style),
            Paragraph("Persistent Volumes", table_cell_style),
            Paragraph("ACID transaction logging and ephemeral sub-millisecond OTP / token caching.", table_cell_style)
        ]
    ]

    deploy_table = Table(deploy_data, colWidths=[90, 110, 115, 189])
    deploy_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), SECONDARY),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(deploy_table)
    story.append(Spacer(1, 15))

    # =========================================================================
    # 8. RECRUITER & EVALUATION SUMMARY
    # =========================================================================
    callout_box = [
        [Paragraph(
            "<b>Key Takeaways for Technical Interviewers & Hiring Managers:</b><br/>"
            "• Demonstrates mastery of distributed transaction consistency (Pessimistic locking, Saga compensating events).<br/>"
            "• High-performance event-driven stream processing using Apache Kafka decouples compute-heavy fraud detection.<br/>"
            "• Production resilience: Redis Token Bucket rate limiting, Idempotency caching, and strict internal service authorization.<br/>"
            "• Modern, type-safe reactive client architecture built with React 19, TypeScript, and Zustand state management.",
            callout_style
        )]
    ]
    callout_table = Table(callout_box, colWidths=[504])
    callout_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#EFF6FF")),
        ('BOX', (0,0), (-1,-1), 1.5, colors.HexColor("#3B82F6")),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(callout_table)

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF generated successfully at: {filename}")

if __name__ == '__main__':
    build_pdf()
