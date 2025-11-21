from django.db import models


class ProjectStatus(models.TextChoices):
    FUNDRAISING = 'fundraising', 'Fundraising'
    FUNDED = 'funded', 'Funded'
    RELEASED = 'released', 'Released'


class MediaType(models.TextChoices):
    IMAGE = 'image', 'Image'
    VIDEO = 'video', 'Video'
