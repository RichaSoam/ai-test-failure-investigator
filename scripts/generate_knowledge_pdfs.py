
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
)
from reportlab.lib import colors
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = ROOT / "knowledge_base"

DOCUMENTS = {
    "app_a": {
        "application_guide.pdf": {
            "title": "Customer Management System - Application Guide",
            "metadata": "Application: app_a | Version: 2.1",
            "sections": [
                ("Purpose", "The Customer Management System allows authorised users to create, view, search, update and delete customer records."),
                ("Authentication", "Users must authenticate with a valid username and password before accessing customer information. Successful authentication redirects the user to the dashboard."),
                ("Customer records", "A customer record contains a unique customer ID, name, email address and status. Only users with appropriate permissions can modify customer records."),
                ("Roles and access", "The application uses role-based access control. A denied action must not modify customer data."),
                ("QA considerations", "During investigation, verify application version, user role, test data and service availability. This guide does not prove the cause of an individual test failure.")
            ]
        },
        "login_specification.pdf": {
            "title": "Login Feature - Functional Specification",
            "metadata": "Application: app_a | Version: 2.1 | Module: login",
            "sections": [
                ("Login fields", "The login page requires a username and password. The password field must mask entered characters."),
                ("Successful login", "Valid credentials authenticate the user and redirect them to the dashboard."),
                ("Invalid credentials", "Invalid credentials must deny access and display an authentication error."),
                ("Login button behaviour", "The Login button must become available after the page has completed loading and the required fields are ready. Automated tests should wait for the relevant page state rather than relying only on a fixed delay."),
                ("Session behaviour", "A session expires after 20 minutes of inactivity. Protected pages require authentication again after expiry."),
                ("Investigation guidance", "Check page readiness, browser console errors, authentication service health and the exact failing step before concluding that a failure is caused by a locator or synchronisation issue.")
            ]
        },
        "known_defects.pdf": {
            "title": "Known Defects - Customer Management System",
            "metadata": "Application: app_a | Version: 2.1 | Module: login",
            "sections": [
                ("APP-A-DEFECT-001: Intermittent Login Button Availability", "Status: Under investigation. Severity: Medium."),
                ("Description", "In version 2.1, the Login button may become available later than expected during periods of elevated server response time. UI automation may fail when attempting to locate or interact with the button too early."),
                ("Observed impact", "Some automated login scenarios may fail intermittently. This issue has not been established as the cause of every login-related failure."),
                ("Suggested investigation", "Check execution timestamps, page-load state, browser console output, server response time and whether the button eventually becomes available."),
                ("Important limitation", "A matching defect description is an investigation lead, not proof of root cause. Confirm the application version and collect execution evidence.")
            ]
        }
    },
    "app_b": {
        "application_guide.pdf": {
            "title": "Payment Processing System - Application Guide",
            "metadata": "Application: app_b | Version: 4.0",
            "sections": [
                ("Purpose", "The Payment Processing System supports payment creation, payment verification, refunds and payment history."),
                ("Payment transactions", "Each payment has a unique transaction ID and a processing status."),
                ("Payment outcomes", "A successful transaction has status SUCCESS. A declined card has status DECLINED."),
                ("Duplicate protection", "Payment operations must not be duplicated when retrying failed requests. Clients should use the supported idempotency mechanism."),
                ("QA considerations", "Before retrying a payment request, verify whether the original request was processed. A timeout does not prove that the transaction failed.")
            ]
        },
        "payment_specification.pdf": {
            "title": "Payment Feature - Functional Specification",
            "metadata": "Application: app_b | Version: 4.0 | Module: payments",
            "sections": [
                ("Payment request", "A payment request includes required payment details and is submitted to the payment processing service."),
                ("Successful payment", "For a valid card and accepted transaction, the service returns a transaction ID and status SUCCESS."),
                ("Declined payment", "For a declined card, the service returns status DECLINED."),
                ("Idempotency", "The system must prevent duplicate payment creation when the same idempotency key is submitted again."),
                ("Verification", "Tests should validate HTTP response status, response body, transaction ID, payment status and duplicate-prevention behaviour.")
            ]
        },
        "release_notes.pdf": {
            "title": "Payment Processing System - Release Notes",
            "metadata": "Application: app_b | Version: 4.0",
            "sections": [
                ("Release overview", "Version 4.0 introduces improvements to payment status validation and duplicate transaction protection."),
                ("Payment status field", "Payment API responses now include a transaction status field. Automated tests should validate that the field is present and contains an allowed value."),
                ("Duplicate transaction protection", "Additional protection was introduced to prevent duplicate payment creation for repeated requests using the same idempotency key."),
                ("QA regression focus", "Regression tests should cover successful payments, declined payments, transaction ID uniqueness, status validation and repeated requests."),
                ("Release note limitation", "These notes describe intended changes. They do not prove that a particular environment has deployed version 4.0.")
            ]
        }
    }
}


def add_page_number(canvas, document):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.2 * cm, "Synthetic QA knowledge document - POC only")
    canvas.drawRightString(19 * cm, 1.2 * cm, f"Page {document.page}")
    canvas.restoreState()


def create_pdf(application, filename, content):
    output_dir = KNOWLEDGE_DIR / application
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / filename

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DocumentTitle",
        parent=styles["Title"],
        fontSize=17,
        leading=22,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#183153"),
        spaceAfter=12,
    )

    metadata_style = ParagraphStyle(
        "Metadata",
        parent=styles["Normal"],
        fontSize=9,
        alignment=TA_CENTER,
        textColor=colors.grey,
        spaceAfter=24,
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#183153"),
        spaceBefore=12,
        spaceAfter=6,
    )

    body_style = ParagraphStyle(
        "SectionBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=15,
        spaceAfter=10,
    )

    story = [
        Paragraph(escape(content["title"]), title_style),
        Paragraph(escape(content["metadata"]), metadata_style),
        Paragraph(
            "<b>Document purpose</b>",
            heading_style
        ),
        Paragraph(
            "This is fictional sample content created for the "
            "AI Test Execution Analysis and Recovery Agent POC.",
            body_style
        ),
    ]

    for heading, text in content["sections"]:
        story.append(Paragraph(escape(heading), heading_style))
        story.append(Paragraph(escape(text), body_style))

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=content["title"],
        author="AI Test Failure Investigator POC",
    )

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    return output_path


def main():
    generated = []

    for application, documents in DOCUMENTS.items():
        for filename, content in documents.items():
            output = create_pdf(
                application,
                filename,
                content
            )
            generated.append(output)
            print(f"Created: {output.relative_to(ROOT)}")

    print("\nPDF generation completed.")
    print(f"Total PDF documents: {len(generated)}")


if __name__ == "__main__":
    main()
