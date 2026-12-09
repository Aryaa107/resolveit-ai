import re
from difflib import SequenceMatcher
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc

from app.models.ticket import Ticket
from app.models.knowledge_document import KnowledgeDocument, ArticleStatus


def classify_incident(description: str):
    text = description.lower()

    categories = {
        "Network": [
            "wifi", "internet", "network", "router",
            "connectivity", "connection"
        ],
        "Hardware": [
            "laptop", "keyboard", "mouse", "monitor",
            "printer", "computer", "screen"
        ],
        "Software": [
            "application", "software", "crash", "bug",
            "install", "installation", "program"
        ],
        "Security": [
            "hacked","hack","virus","malware","phishing",
            "unauthorized","suspicious","ransomware","data breach","cyberattack","cyber attack"
        ],

        "Access": [
            "password", "login", "account", "locked",
            "access", "authentication"
        ]
    }

    category = "General"

    for name, keywords in categories.items():
        if any(keyword in text for keyword in keywords):
            category = name
            break

    critical_keywords = [
        "server down", "data breach", "ransomware",
        "entire network down"
    ]

    high_keywords = [
        "not working", "unable to access",
        "multiple users", "business stopped"
    ]

    if any(word in text for word in critical_keywords):
        priority = "Critical"
    elif any(word in text for word in high_keywords):
        priority = "High"
    elif category in ["Network", "Security"]:
        priority = "Medium"
    else:
        priority = "Low"

    return {
        "category": category,
        "suggested_priority": priority
    }


def suggest_solutions(description: str):
    text = description.lower()

    if any(word in text for word in ["wifi", "internet", "network", "router"]):
        suggestions = [
            "Check whether the network cable or WiFi connection is active.",
            "Restart the router or network adapter if permitted.",
            "Verify IP configuration and DNS settings.",
            "Contact the network administrator if connectivity remains unavailable."
        ]

    elif any(word in text for word in ["laptop", "keyboard", "mouse", "monitor", "printer", "hardware"]):
        suggestions = [
            "Check the physical connections and power supply.",
            "Restart the affected device.",
            "Check device drivers and hardware status.",
            "Contact hardware support if the issue persists."
        ]

    elif any(word in text for word in ["password", "login", "account", "locked", "access"]):
        suggestions = [
            "Verify the username and login credentials.",
            "Check whether the account is locked or disabled.",
            "Use the approved password-reset procedure.",
            "Contact the system administrator if access is still unavailable."
        ]

    elif any(word in text for word in ["virus", "malware", "phishing", "hacked"]):
        suggestions = [
            "Avoid opening suspicious links or attachments.",
            "Disconnect the affected device from the network if compromise is suspected.",
            "Report the incident to the security team immediately.",
            "Follow the organization's incident response procedure."
        ]

    elif any(word in text for word in ["software", "application", "crash", "bug", "install"]):
        suggestions = [
            "Restart the affected application.",
            "Check for available software updates.",
            "Review application error messages and logs.",
            "Contact application support if the issue continues."
        ]

    else:
        suggestions = [
            "Restart the affected system if safe to do so.",
            "Record the exact error message.",
            "Check whether other users are experiencing the same issue.",
            "Escalate the incident to the IT support team."
        ]

    return {"suggestions": suggestions}


def _text_similarity(text1: str, text2: str) -> float:
    """Calculate similarity ratio between two texts."""
    return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()


def _extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
    """Extract important keywords from text."""
    # Remove common stop words
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those',
        'my', 'your', 'his', 'her', 'its', 'our', 'their', 'i', 'you', 'he', 'she',
        'it', 'we', 'they', 'me', 'him', 'us', 'them', 'am', 'is', 'was', 'were'
    }
    
    words = re.findall(r'\b[a-z]{3,}\b', text.lower())
    keywords = [w for w in words if w not in stop_words and len(w) > 2]
    
    # Count frequency and return top keywords
    from collections import Counter
    freq = Counter(keywords)
    return [word for word, _ in freq.most_common(max_keywords)]


def find_similar_tickets(
    db: Session,
    description: str,
    exclude_ticket_id: int = None,
    limit: int = 5,
    threshold: float = 0.3
) -> List[Dict[str, Any]]:
    """Find similar tickets based on description similarity."""
    keywords = _extract_keywords(description)
    if not keywords:
        return []
    
    query = db.query(Ticket)
    if exclude_ticket_id:
        query = query.filter(Ticket.id != exclude_ticket_id)
    
    # Build search conditions
    conditions = []
    for kw in keywords:
        conditions.append(Ticket.description.ilike(f"%{kw}%"))
        conditions.append(Ticket.title.ilike(f"%{kw}%"))
    
    if conditions:
        query = query.filter(or_(*conditions))
    
    tickets = query.order_by(Ticket.created_at.desc()).limit(50).all()
    
    similar = []
    for ticket in tickets:
        similarity = _text_similarity(description, ticket.description)
        if similarity >= threshold:
            similar.append({
                "ticket_id": ticket.id,
                "ticket_number": ticket.ticket_number,
                "title": ticket.title,
                "category": ticket.category,
                "priority": ticket.priority.value if hasattr(ticket.priority, 'value') else str(ticket.priority),
                "status": ticket.status.value if hasattr(ticket.status, 'value') else str(ticket.status),
                "similarity_score": round(similarity, 2),
                "resolution_notes": ticket.resolution_notes
            })
    
    # Sort by similarity score descending
    similar.sort(key=lambda x: x["similarity_score"], reverse=True)
    return similar[:limit]


def find_relevant_articles(
    db: Session,
    description: str,
    limit: int = 5,
    threshold: float = 0.2
) -> List[Dict[str, Any]]:
    """Find relevant knowledge base articles based on description."""
    keywords = _extract_keywords(description)
    if not keywords:
        return []
    
    # Search published articles
    query = db.query(KnowledgeDocument).filter(
        KnowledgeDocument.status == ArticleStatus.PUBLISHED
    )
    
    # Build search conditions
    conditions = []
    for kw in keywords:
        conditions.append(KnowledgeDocument.title.ilike(f"%{kw}%"))
        conditions.append(KnowledgeDocument.content.ilike(f"%{kw}%"))
        conditions.append(KnowledgeDocument.summary.ilike(f"%{kw}%"))
        conditions.append(KnowledgeDocument.tags.ilike(f"%{kw}%"))
    
    if conditions:
        query = query.filter(or_(*conditions))
    
    articles = query.order_by(desc(KnowledgeDocument.view_count)).limit(50).all()
    
    relevant = []
    for article in articles:
        # Calculate similarity with title and summary
        title_sim = _text_similarity(description, article.title)
        summary_sim = _text_similarity(description, article.summary or "")
        content_sim = _text_similarity(description, article.content[:500])
        
        # Weighted similarity
        max_sim = max(title_sim * 0.5, summary_sim * 0.3, content_sim * 0.2)
        
        if max_sim >= threshold:
            category = article.category
            relevant.append({
                "article_id": article.id,
                "title": article.title,
                "summary": article.summary,
                "category": category.name if category else None,
                "tags": article.tags,
                "helpful_count": article.helpful_count,
                "view_count": article.view_count,
                "relevance_score": round(max_sim, 2)
            })
    
    # Sort by relevance score descending
    relevant.sort(key=lambda x: x["relevance_score"], reverse=True)
    return relevant[:limit]


def get_ai_insights(
    db: Session,
    description: str,
    ticket_id: int = None
) -> Dict[str, Any]:
    """Get comprehensive AI insights for a ticket description."""
    classification = classify_incident(description)
    solutions = suggest_solutions(description)
    similar_tickets = find_similar_tickets(db, description, exclude_ticket_id=ticket_id)
    relevant_articles = find_relevant_articles(db, description)
    
    # Check for potential duplicates
    duplicates = [t for t in similar_tickets if t["similarity_score"] > 0.7]
    
    return {
        "classification": classification,
        "solutions": solutions,
        "similar_tickets": similar_tickets,
        "relevant_articles": relevant_articles,
        "duplicate_warning": len(duplicates) > 0,
        "potential_duplicates": duplicates
    }