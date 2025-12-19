from django.core.management.base import BaseCommand

from chat.models import Document
from chat.rag import text_to_vector

SAMPLE_DOCS = [
    {
        'title': 'Onboarding',
        'content': 'Use /signup then /login to obtain a JWT token before calling /chat.',
    },
    {
        'title': 'RAG Flow',
        'content': 'The chatbot retrieves relevant documents and combines them with model output.',
    },
    {
        'title': 'Cleanup Policy',
        'content': 'Chat sessions older than 30 days are purged by a background job.',
    },
]


class Command(BaseCommand):
    help = 'Seed example documents for retrieval.'

    def handle(self, *args, **options):
        created = 0
        for doc_data in SAMPLE_DOCS:
            doc, was_created = Document.objects.get_or_create(title=doc_data['title'], defaults=doc_data)
            if was_created or not doc.embedding:
                doc.embedding = text_to_vector(doc.content).tolist()
                doc.save()
            created += 1 if was_created else 0
        self.stdout.write(self.style.SUCCESS(f'Seeded {created} documents (existing preserved).'))
