from datetime import datetime
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from .models import Chambre, ServiceAdditionnel, Reservation, TachePersonnel, ProfilClient, PhotoGalerie

def accueil(request):
    date_arrivee = request.GET.get('date_arrivee')
    date_depart = request.GET.get('date_depart')
    
    # Par défaut, on prend toutes les chambres disponibles
    chambres = Chambre.objects.filter(disponible=True)
    
    # Si le client a renseigné des dates de recherche
    if date_arrivee and date_depart:
        try:
            # On convertit les dates textuelles en objets date
            d_arr = datetime.strptime(date_arrivee, '%Y-%m-%d').date()
            d_dep = datetime.strptime(date_depart, '%Y-%m-%d').date()
            
            if d_arr < d_dep:
                # On cherche les chambres qui ont un conflit sur cette période
                reservations_conflit = Reservation.objects.filter(
                    date_arrivee__lt=d_dep,
                    date_depart__gt=d_arr
                ).values_list('chambre_id', flat=True)
                
                # On exclut ces chambres de la liste affichée
                chambres = chambres.exclude(id__in=reservations_conflit)
        except ValueError:
            pass # Si le format de date est incorrect, on ignore le filtre

    services = ServiceAdditionnel.objects.all()
    return render(request, 'hotel/accueil.html', {
        'chambres': chambres, 
        'services': services,
        'date_arrivee': date_arrivee or '',
        'date_depart': date_depart or ''
    })

@login_required
def reserver_chambre(request, chambre_id):
    chambre = get_object_or_404(Chambre, id=chambre_id)
    services_disponibles = ServiceAdditionnel.objects.all()
    
    if request.method == 'POST':
        date_arrivee_str = request.POST.get('date_arrivee')
        date_depart_str = request.POST.get('date_depart')
        services_ids = request.POST.getlist('services')
        
        if date_arrivee_str and date_depart_str:
            try:
                date_arrivee = datetime.strptime(date_arrivee_str, '%Y-%m-%d').date()
                date_depart = datetime.strptime(date_depart_str, '%Y-%m-%d').date()
                
                if date_arrivee >= date_depart:
                    erreur = "La date de départ doit être postérieure à la date d'arrivée."
                    return render(request, 'hotel/reserver.html', {
                        'chambre': chambre,
                        'services_disponibles': services_disponibles,
                        'erreur': erreur,
                        'date_arrivee': date_arrivee_str,
                        'date_depart': date_depart_str
                    })
                
                # Vérification automatique des conflits de dates
                conflits = Reservation.objects.filter(
                    chambre=chambre,
                    date_arrivee__lt=date_depart,
                    date_depart__gt=date_arrivee
                )
                
                if conflits.exists():
                    erreur = "Désolé, cette chambre est déjà réservée pour ces dates."
                    return render(request, 'hotel/reserver.html', {
                        'chambre': chambre,
                        'services_disponibles': services_disponibles,
                        'erreur': erreur,
                        'date_arrivee': date_arrivee_str,
                        'date_depart': date_depart_str
                    })
                else:
                    # Création de la réservation
                    reservation = Reservation.objects.create(
                        client=request.user,
                        chambre=chambre,
                        date_arrivee=date_arrivee,
                        date_depart=date_depart,
                        validee=True
                    )
                    
                    # Enregistrement des services additionnels sélectionnés
                    if services_ids:
                        services = ServiceAdditionnel.objects.filter(id__in=services_ids)
                        reservation.services.set(services)
                    
                    # Attribution des points de fidélité (10 points par nuit)
                    nb_nuits = (reservation.date_depart - reservation.date_arrivee).days
                    if nb_nuits <= 0:
                        nb_nuits = 1
                    points_gagnes = nb_nuits * 10
                    
                    profil, created = ProfilClient.objects.get_or_create(user=request.user)
                    profil.points_fidelite += points_gagnes
                    profil.save()
                    
                    return redirect('espace_client')
            except ValueError:
                erreur = "Format de date invalide."
                return render(request, 'hotel/reserver.html', {
                    'chambre': chambre,
                    'services_disponibles': services_disponibles,
                    'erreur': erreur
                })
        else:
            erreur = "Veuillez remplir toutes les dates obligatoires."
            return render(request, 'hotel/reserver.html', {
                'chambre': chambre,
                'services_disponibles': services_disponibles,
                'erreur': erreur
            })
            
    context = {
        'chambre': chambre,
        'services_disponibles': services_disponibles
    }
    return render(request, 'hotel/reserver.html', context)

@login_required
def espace_client(request):
    reservations = Reservation.objects.filter(client=request.user)
    profil, created = ProfilClient.objects.get_or_create(user=request.user)
    
    return render(request, 'hotel/espace_client.html', {
        'reservations': reservations,
        'profil': profil
    })

@login_required
def telecharger_facture(request, reservation_id):
    reservation = get_object_or_404(Reservation, id=reservation_id, client=request.user)
    
    # Calcul du nombre de nuits et des montants
    nb_nuits = (reservation.date_depart - reservation.date_arrivee).days
    if nb_nuits <= 0:
        nb_nuits = 1
        
    prix_chambre = nb_nuits * reservation.chambre.categorie.tarif_nuit
    prix_services = sum(service.prix for service in reservation.services.all())
    montant_total = prix_chambre + prix_services
    
    context = {
        'reservation': reservation,
        'nb_nuits': nb_nuits,
        'prix_chambre': prix_chambre,
        'prix_services': prix_services,
        'montant_total': montant_total
    }
    return render(request, 'hotel/facture.html', context)

@staff_member_required
def tableau_bord_admin(request):
    chambres = Chambre.objects.all()
    total_chambres = chambres.count()
    
    reservations = Reservation.objects.all()
    total_reservations = reservations.count()
    reservations_validees = reservations.filter(validee=True)
    
    # Calcul des revenus générés (somme des montants totaux)
    revenus_totaux = sum([r.calculer_montant_total() for r in reservations_validees]) or 0
    
    # Calcul du taux d'occupation basique (réservations validées / total chambres)
    taux_occupation = 0
    if total_chambres > 0:
        taux_occupation = round((reservations_validees.count() / total_chambres) * 100, 1)

    context = {
        'total_chambres': total_chambres,
        'total_reservations': total_reservations,
        'reservations_validees': reservations_validees.count(),
        'revenus_totaux': revenus_totaux,
        'taux_occupation': taux_occupation,
        'dernieres_reservations': reservations.order_by('-id')[:5],
    }
    return render(request, 'hotel/tableau_bord_admin.html', context)

@staff_member_required
def gestion_check_in_out(request):
    reservations = Reservation.objects.all().order_by('date_arrivee')
    
    if request.method == 'POST':
        reservation_id = request.POST.get('reservation_id')
        nouveau_statut = request.POST.get('nouveau_statut')
        reservation = get_object_or_404(Reservation, id=reservation_id)
        
        if nouveau_statut in ['confirmee', 'check_in', 'check_out', 'annulee']:
            reservation.statut = nouveau_statut
            reservation.save()
            return redirect('gestion_check_in_out')
            
    return render(request, 'hotel/gestion_check_in_out.html', {'reservations': reservations})

@staff_member_required
def gestion_personnel_taches(request):
    taches = TachePersonnel.objects.all().order_by('-date_creation')
    
    if request.method == 'POST':
        if 'tache_id' in request.POST:
            tache_id = request.POST.get('tache_id')
            nouveau_statut = request.POST.get('nouveau_statut')
            tache = get_object_or_404(TachePersonnel, id=tache_id)
            if nouveau_statut in ['a_faire', 'en_cours', 'termine']:
                tache.statut = nouveau_statut
                tache.save()
        else:
            titre = request.POST.get('titre')
            description = request.POST.get('description')
            assigne_a_id = request.POST.get('assigne_a')
            role_concerne = request.POST.get('role_concerne')
            
            if titre and assigne_a_id:
                assigne_a = get_object_or_404(User, id=assigne_a_id)
                TachePersonnel.objects.create(
                    titre=titre,
                    description=description,
                    assigne_a=assigne_a,
                    role_concerne=role_concerne
                )
        return redirect('gestion_personnel_taches')
        
    employes = User.objects.filter(is_staff=True)
    return render(request, 'hotel/gestion_personnel.html', {'taches': taches, 'employes': employes})

def galerie_visite_virtuelle(request):
    categorie_filtre = request.GET.get('categorie', 'tous')
    
    if categorie_filtre and categorie_filtre != 'tous':
        photos = PhotoGalerie.objects.filter(categorie=categorie_filtre).order_by('-date_ajout')
    else:
        photos = PhotoGalerie.objects.all().order_by('-date_ajout')

    context = {
        'photos': photos,
        'categorie_actuelle': categorie_filtre,
    }
    return render(request, 'hotel/galerie.html', context)