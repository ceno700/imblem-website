from django.db import models
from ..utils.auth_user import User


class CreatedUpdatedBy(models.Model):
    created_by = models.ForeignKey(User, related_name='%(class)s_created',
                                   on_delete=models.SET_NULL, null=True,
                                   blank=True)
    updated_by = models.ForeignKey(User, related_name='%(class)s_updated',
                                   on_delete=models.SET_NULL, null=True,
                                   blank=True)

    class Meta:
        abstract = True
