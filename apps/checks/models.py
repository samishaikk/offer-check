import uuid
from django.db import models

class Entity(models.Model):
    class Kind(models.TextChoices):
        UPI = 'upi','UPI ID'
        PHONE = 'phone','Phone'
        EMAIL = 'email','Email'
        DOMAIN = 'domain','Domain'
        URL = 'url','URL'
        
    kind = models.CharField(max_length = 10, choices = Kind.choices)
    value = models.CharField(max_length = 255)
    first_seen = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = 'entities'
        constraints = [
            models.UniqueConstraint(fields=['kind','value'], name = 'unique_entity'),
        ]
    
    def __str__(self):
        return f'{self.kind}:{self.value}'
    

class Scan(models.Model):
    class Source(models.TextChoices):
        WEB = 'web','Web'
        API = 'api','API'
        TELEGRAM = 'telegram','Telegram'
        
    class InputType(models.TextChoices):
        TEXT = 'text','Text'
        EMAIL = 'email','Email'
        URL = 'url',"URL"
        
    class Status(models.TextChoices):
        PENDING = 'pending','Pending'
        PROCESSING = 'processing','Processing'
        DONE = 'done','Done'
        FAILED = 'failed','Failed'
        
    class Verdict(models.TextChoices):
        LOW = 'low','Low risk'
        SUSPICIOUS = 'suspicious','Suspicious'
        HIGH_RISK = 'high_risk','High risk'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.CharField(max_length=10, choices=Source.choices)
    input_type = models.CharField(max_length=10, choices=InputType.choices)
    raw_input = models.TextField(blank=True)  
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    score = models.PositiveSmallIntegerField(null=True, blank=True)
    verdict = models.CharField(max_length=12, choices=Verdict.choices, blank=True)
    error = models.TextField(blank=True)
    client_hash = models.CharField(max_length=64, blank=True)  # hashed IP / Telegram ID
    telegram_chat_id = models.BigIntegerField(null=True, blank=True)  # cleared once the reply is sent
    
    model_version = models.ForeignKey(
        'ModelVersion',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='scans',
    )
    entities = models.ManyToManyField(Entity, related_name="scans", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields = ['status','created_at']),]
        constraints = [
            models.CheckConstraint(
                condition = models.Q(score__isnull=True) | models.Q(score__lte = 100),
                name = 'score_at_most_100',
            ),
        ]
    
    def __str__(self):
        return f"{self.id} ({self.status})"
    

class Signal(models.Model):
    scan = models.ForeignKey(Scan, on_delete=models.CASCADE, related_name='signals')
    code = models.CharField(max_length=40) #for example : FEE_REQUEST
    points = models.SmallIntegerField()
    evidence = models.CharField(max_length=300)
    
    class Meta:
        constraints = [models.UniqueConstraint(fields = ['scan','code'],name = 'one_signal_code_per_scan'),]
        
    def __str__(self):
        return f"{self.code} ({self.points:+d})"

class KnownCompany(models.Model):
    name = models.CharField(max_length=120, unique=True)
    aliases = models.JSONField(default=list, blank=True)  # e.g.["tcs", "tata consultancy services"]
    official_domains = models.JSONField(default=list, blank=True)  # e.g. ["tcs.com"]

    class Meta:
        verbose_name_plural = "known companies"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ModelVersion(models.Model):
    version = models.CharField(max_length=20, unique=True)  
    file_path = models.CharField(max_length=255)
    metrics = models.JSONField(default=dict, blank=True)  
    is_active = models.BooleanField(default=False)
    trained_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["is_active"],
                condition=models.Q(is_active=True),
                name="only_one_active_model",
            ),
        ]

    def __str__(self):
        return f"{self.version}{' (active)' if self.is_active else ''}"