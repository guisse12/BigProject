from django.contrib import admin
from .models import (
    CategorieChambre, 
    Chambre, 
    ServiceAdditionnel, 
    Reservation, 
    TachePersonnel, 
    ProfilClient, 
    PhotoGalerie
)

admin.site.register(CategorieChambre)
admin.site.register(Chambre)
admin.site.register(ServiceAdditionnel)
admin.site.register(Reservation)
admin.site.register(TachePersonnel)
admin.site.register(ProfilClient)

@admin.register(PhotoGalerie)
class PhotoGalerieAdmin(admin.ModelAdmin):
    list_display = ('titre', 'categorie', 'date_ajout')
    list_filter = ('categorie',)
    search_fields = ('titre', 'description')