import factory
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import datetime, timedelta
from tests.factories import UserFactory

User = get_user_model()


class ThreadFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "messaging.Thread"
    
    sender = factory.SubFactory(UserFactory)
    recipient = factory.SubFactory(UserFactory)
    subject = factory.Faker("sentence", nb_words=4)
    is_active = True
    is_pinned_by_sender = False
    is_pinned_by_recipient = False
    
    @factory.post_generation
    def messages(self, create, extracted, **kwargs):
        if not create:
            return
        
        if extracted:
            for message in extracted:
                self.messages.add(message)
        else:
            # Create some default messages
            MessageFactory.create_batch(
                3, 
                thread=self, 
                sender=self.sender,
                created_at=factory.Iterator([
                    timezone.now() - timedelta(minutes=30),
                    timezone.now() - timedelta(minutes=20),
                    timezone.now() - timedelta(minutes=10)
                ])
            )


class MessageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "messaging.Message"
    
    thread = factory.SubFactory(ThreadFactory, sender=factory.SelfAttribute('..sender'))
    sender = factory.SubFactory(UserFactory)
    content = factory.Faker("text", max_nb_chars=500)
    is_read = False
    read_at = None
    deleted_for_sender = False
    deleted_for_recipient = False
    
    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        # Override to ensure thread is saved before message
        thread = kwargs.get('thread')
        if thread and not thread.pk:
            thread.save()
        return super()._create(model_class, *args, **kwargs)
    
    @factory.post_generation
    def mark_as_read(self, create, extracted, **kwargs):
        if extracted:
            self.is_read = True
            self.read_at = timezone.now()
            self.save()


class SavedMessagesThreadFactory(ThreadFactory):
    """Factory for 'Saved Messages' threads (conversation with self)"""
    recipient = factory.SelfAttribute('..sender')
    subject = "Saved Messages"
