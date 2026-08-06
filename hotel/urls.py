from django.urls import path
from . import views

urlpatterns = [
    path('', views.accueil, name='accueil'),
    path('reserver/<int:chambre_id>/', views.reserver_chambre, name='reserver_chambre'),
    path('espace_client/', views.espace_client, name='espace_client'),
    path('facture/<int:reservation_id>/', views.telecharger_facture, name='telecharger_facture'),
    path('admin-dashboard/', views.tableau_bord_admin, name='tableau_bord_admin'),
    path('staff/check-in-out/', views.gestion_check_in_out, name='gestion_check_in_out'),
    path('staff/personnel/', views.gestion_personnel_taches, name='gestion_personnel_taches'),
    path('galerie/', views.galerie_visite_virtuelle, name='galerie_visite'),
]