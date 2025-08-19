"""
PDF Report Generator for CGM Billing Reports
"""

import io
from datetime import datetime
from typing import Dict, Any
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


def generate_billing_pdf(billing_data: Dict[str, Any]) -> bytes:
    """
    Generate a PDF billing report for CGM data interpretation.
    
    Args:
        billing_data: Dictionary containing billing information
        
    Returns:
        PDF bytes
    """
    if not REPORTLAB_AVAILABLE:
        raise ImportError("reportlab package is required for PDF generation")
    
    # Create a bytes buffer for the PDF
    buffer = io.BytesIO()
    
    # Create the PDF document
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                           rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Get styles
    styles = getSampleStyleSheet()
    
    # Create custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=1,  # Center alignment
        textColor=colors.darkblue
    )
    
    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=20,
        textColor=colors.darkgreen
    )
    
    normal_style = styles['Normal']
    normal_style.fontSize = 10
    normal_style.spaceAfter = 12
    
    # Title
    title = Paragraph("CPT 95251 Billing Report", title_style)
    elements.append(title)
    elements.append(Spacer(1, 12))
    
    # Report metadata table
    metadata = [
        ['Report Generated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
        ['Signature Date:', billing_data['signed_at']],
        ['Hours of Data:', f"{billing_data['hours_of_data']} hours"],
        ['CPT Code:', '95251 - Professional interpretation of CGM data']
    ]
    
    metadata_table = Table(metadata, colWidths=[2*inch, 4*inch])
    metadata_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    elements.append(metadata_table)
    elements.append(Spacer(1, 20))
    
    # Billing Justification
    justification_title = Paragraph("Billing Justification", subtitle_style)
    elements.append(justification_title)
    
    justification_text = Paragraph(billing_data['justification'], normal_style)
    elements.append(justification_text)
    elements.append(Spacer(1, 20))
    
    # Clinical Interpretation
    interpretation_title = Paragraph("Clinical Interpretation", subtitle_style)
    elements.append(interpretation_title)
    
    # Split interpretation into paragraphs for better formatting
    interpretation_lines = billing_data['interpretation_summary'].split('\n')
    for line in interpretation_lines:
        if line.strip():
            para = Paragraph(line.strip(), normal_style)
            elements.append(para)
    
    elements.append(Spacer(1, 20))
    
    # Footer
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.grey,
        alignment=1  # Center alignment
    )
    
    footer = Paragraph(
        "This report was generated automatically for billing documentation purposes. "
        "All clinical interpretations should be reviewed by qualified healthcare providers.",
        footer_style
    )
    elements.append(footer)
    
    # Build PDF
    doc.build(elements)
    
    # Get the PDF bytes
    pdf_bytes = buffer.getvalue()
    buffer.close()
    
    return pdf_bytes


def is_pdf_generation_available() -> bool:
    """
    Check if PDF generation is available.
    
    Returns:
        True if reportlab is available, False otherwise
    """
    return REPORTLAB_AVAILABLE
