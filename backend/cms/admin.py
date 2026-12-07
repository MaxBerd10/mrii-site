from django.contrib import admin, messages
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group, User
from django.urls import reverse
from django.utils.html import format_html

from . import models
from .admin_site import mrii_admin_site
from .i18n_fill import autofill_from_uz
from .utils import absolute_frontend_url


mrii_admin_site.register(User, UserAdmin)
mrii_admin_site.register(Group, GroupAdmin)


def thumb(url_field, file_field):
    """Admin list_display thumbnail. Bound as ModelAdmin method → (self, obj)."""

    @admin.display(description='Rasm')
    def _thumb(self, obj):
        url = ''
        f = getattr(obj, file_field, None)
        if f:
            try:
                url = f.url
            except ValueError:
                url = ''
        if not url:
            url = absolute_frontend_url(getattr(obj, url_field, '') or '')
        if not url:
            return '—'
        return format_html(
            '<img src="{}" style="height:44px;width:44px;object-fit:cover;border-radius:10px;'
            'box-shadow:0 4px 10px rgba(12,27,42,.12);" alt="" />',
            url,
        )

    return _thumb


def big_preview(url_field, file_field):
    """Readonly change-form preview — shows the actual picture, not just a URL link."""

    @admin.display(description='Joriy rasm')
    def _big_preview(self, obj):
        url = ''
        f = getattr(obj, file_field, None)
        if f:
            try:
                url = f.url
            except ValueError:
                url = ''
        if not url:
            url = absolute_frontend_url(getattr(obj, url_field, '') or '')
        if not url:
            return 'Hozircha rasm yo‘q.'
        return format_html(
            '<img src="{}" style="max-height:160px;max-width:100%;border-radius:12px;'
            'box-shadow:0 6px 16px rgba(12,27,42,.15);" alt="" />',
            url,
        )

    return _big_preview


LANG_UZ = 'Faqat o‘zbekcha yozing — asosiy matn shu yerda.'
LANG_RU = (
    'Yuqoridagi «Rus va inglizchani to‘ldirish» tugmasi bilan avtomatik to‘ldiriladi. '
    'Kerak bo‘lsa qo‘lda tuzating.'
)
LANG_EN = LANG_RU
IMG_HELP = 'Yangi rasm yuklang yoki tayyor URL qoldiring. Yuklangan rasm ustunlik qiladi.'
VIDEO_HELP = (
    'MP4 yuklang — to‘liq sifat saqlanadi. '
    'Yuklangan fayl «video yo‘li» dan ustun. Katta fayllar 512 MB gacha.'
)
SLUG_HELP = (
    'Havolaning (URL) oxirgi qismi — sarlavhadan avtomatik hosil bo‘ladi. '
    'Odatda tegishning hojati yo‘q; faqat lotin harflar va chiziqcha ishlating.'
)
AUTO_TIP = (
    'O‘zbekcha yozing, keyin yuqoridagi «Rus va inglizchani to‘ldirish» tugmasini bosing — '
    'maydonlar forma ichida to‘ldiriladi. So‘ng Saqlash.'
)


class AutoTranslateAdmin(admin.ModelAdmin):
    """Admin forms get a button that fills RU/EN inputs from UZ (visible before save)."""

    class Media:
        js = ('cms/auto_translate.js?v=2',)
        css = {'all': ('cms/auto_translate.css',)}

    def get_changeform_initial_data(self, request):
        data = super().get_changeform_initial_data(request)
        if hasattr(self.model, 'order'):
            last = (
                self.model.objects.order_by('-order')
                .values_list('order', flat=True)
                .first()
            )
            data['order'] = max(int(last or 0), 0) + 1
        return data

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == 'order' and field is not None:
            field.help_text = '1 = birinchi o‘rin, 2 = ikkinchi… (0 emas).'
            if not getattr(field, 'initial', None):
                field.initial = 1
        return field

    def save_model(self, request, obj, form, change):
        # Backup: still fill empty RU/EN on save if user skipped the button
        if hasattr(obj, 'order') and (obj.order is None or int(obj.order) < 1):
            obj.order = 1
        filled = autofill_from_uz(obj)
        super().save_model(request, obj, form, change)
        if filled:
            self.message_user(
                request,
                f'Saqlashda {len(filled)} ta bo‘sh RU/EN maydon ham to‘ldirildi.',
                level=messages.SUCCESS,
            )

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        filled_total = 0
        for obj in instances:
            filled_total += len(autofill_from_uz(obj))
            obj.save()
        formset.save_m2m()
        for obj in formset.deleted_objects:
            obj.delete()
        if filled_total:
            self.message_user(
                request,
                f'Ichki ro‘yxatda {filled_total} ta maydon avtomatik tarjima qilindi.',
                level=messages.SUCCESS,
            )


class EducationProgramInline(admin.TabularInline):
    model = models.EducationProgram
    extra = 1
    fields = (
        'order',
        'name_uz',
        'name_ru',
        'name_en',
        'duration_uz',
        'duration_ru',
        'duration_en',
        'spots',
    )
    verbose_name = 'Dastur'
    verbose_name_plural = 'Dasturlar (shu yo‘nalish ichida)'


@admin.register(models.SiteSettings, site=mrii_admin_site)
class SiteSettingsAdmin(AutoTranslateAdmin):
    fieldsets = (
        ('Aloqa ma’lumotlari', {
            'description': (
                'Sayt bo‘ylab ishlatiladigan telefon, Telegram, Instagram, pochta va xarita manzili. '
                'O‘zgartirsangiz, saytdagi hamma joyda (yuqori panel, pastki qism, shifokor sahifalari, tugmalar, chat yordamchi) yangilanadi. '
                'Maydonni bo‘sh qoldirsangiz, hozirgi qiymat saqlanadi.'
            ),
            'fields': (
                'contact_phone', 'contact_telegram_url', 'contact_instagram_url',
                'contact_website', 'contact_email', 'contact_map_query',
                'contact_admissions_phones',
            ),
        }),
        ('Institut nomi va shior (ixtiyoriy)', {
            'classes': ('collapse',),
            'description': 'Institut nomi va shior — bosh sahifa brendi.',
            'fields': (
                'institute_name',
                'badge_uz', 'badge_ru', 'badge_en',
                'slogan_uz', 'slogan_ru', 'slogan_en',
            ),
        }),
        ('Huquqiy matnlar (ixtiyoriy)', {
            'classes': ('collapse',),
            'description': 'Sayt pastidagi mualliflik huquqi va litsenziya matnlari.',
            'fields': (
                'copyright_uz', 'copyright_ru', 'copyright_en',
                'license_uz', 'license_ru', 'license_en',
            ),
        }),
    )

    def has_add_permission(self, request):
        return not models.SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.Hero, site=mrii_admin_site)
class HeroAdmin(AutoTranslateAdmin):
    fieldsets = (
        ('O‘zbekcha', {
            'description': f'{LANG_UZ} {AUTO_TIP}',
            'fields': ('title1_uz', 'title2_uz', 'tagline_uz', 'description_uz'),
        }),
        ('Русский', {
            'classes': ('collapse',),
            'description': LANG_RU,
            'fields': ('title1_ru', 'title2_ru', 'tagline_ru', 'description_ru'),
        }),
        ('English', {
            'classes': ('collapse',),
            'description': LANG_EN,
            'fields': ('title1_en', 'title2_en', 'tagline_en', 'description_en'),
        }),
        ('Rasm', {
            'description': IMG_HELP,
            'fields': ('image', 'image_url', 'certs'),
        }),
    )

    def has_add_permission(self, request):
        return not models.Hero.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.HomePage, site=mrii_admin_site)
class HomePageAdmin(AutoTranslateAdmin):
    fieldsets = (
        ('Bosh sahifa matni — o‘zbekcha', {
            'description': f'{LANG_UZ} {AUTO_TIP}',
            'fields': ('eyebrow_uz', 'title_lead_uz', 'title_em_uz', 'lead_uz'),
        }),
        ('Bosh sahifa matni — Русский', {
            'classes': ('collapse',),
            'description': LANG_RU,
            'fields': ('eyebrow_ru', 'title_lead_ru', 'title_em_ru', 'lead_ru'),
        }),
        ('Bosh sahifa matni — English', {
            'classes': ('collapse',),
            'description': LANG_EN,
            'fields': ('eyebrow_en', 'title_lead_en', 'title_em_en', 'lead_en'),
        }),
        ('Asosiy rasm', {
            'description': IMG_HELP + ' Bu rasm bosh sahifadagi shifokorlar kollaji o‘rnida chiqadi.',
            'fields': ('team_image', 'team_image_url'),
        }),
        ('Bosh sahifa raqamlari', {
            'description': 'Bu 4 ta raqam bosh sahifaning birinchi ekranida ko‘rinadi. Masalan: 11+, 100+, 2008, ISO 9001.',
            'fields': (
                ('metric_1_value', 'metric_1_label_uz'),
                ('metric_2_value', 'metric_2_label_uz'),
                ('metric_3_value', 'metric_3_label_uz'),
                ('metric_4_value', 'metric_4_label_uz'),
            ),
        }),
        ('Raqamlar — Русский / English', {
            'classes': ('collapse',),
            'description': 'Raqamlar o‘zgarmaydi; faqat izohlarini to‘ldiring.',
            'fields': (
                ('metric_1_label_ru', 'metric_1_label_en'),
                ('metric_2_label_ru', 'metric_2_label_en'),
                ('metric_3_label_ru', 'metric_3_label_en'),
                ('metric_4_label_ru', 'metric_4_label_en'),
            ),
        }),
    )

    def has_add_permission(self, request):
        return not models.HomePage.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.Specialty, site=mrii_admin_site)
class SpecialtyAdmin(AutoTranslateAdmin):
    list_display = ('name_uz', 'slug', 'doctor_count', 'order', 'is_active', 'preview')
    list_editable = ('order', 'is_active')
    search_fields = ('name_uz', 'name_ru', 'name_en', 'slug')
    prepopulated_fields = {'slug': ('name_uz',)}
    list_per_page = 25
    preview = thumb('image_url', 'image')
    image_preview = big_preview('image_url', 'image')
    readonly_fields = ('image_preview',)
    fieldsets = (
        (None, {
            'description': 'Faqat o‘zbekcha yozing — ruscha va inglizchasi saqlaganda o‘zi tarjima qilinadi.',
            'fields': ('name_uz', 'desc_uz', 'overview_uz', 'image_preview', 'image', 'is_active'),
        }),
        ('Qo‘shimcha (ixtiyoriy)', {
            'classes': ('collapse',),
            'description': 'Ro‘yxat maydonlarida har bir bandni yangi qatordan yozing.',
            'fields': ('conditions_uz', 'services_uz', 'diagnostics_uz', 'doctor_count', 'icon', 'image_url'),
        }),
        ('Русский (avtomatik tarjima)', {
            'classes': ('collapse',),
            'description': LANG_RU,
            'fields': (
                'name_ru', 'desc_ru', 'overview_ru',
                'conditions_ru', 'services_ru', 'diagnostics_ru',
            ),
        }),
        ('English (avtomatik tarjima)', {
            'classes': ('collapse',),
            'description': LANG_EN,
            'fields': (
                'name_en', 'desc_en', 'overview_en',
                'conditions_en', 'services_en', 'diagnostics_en',
            ),
        }),
        ('Texnik sozlamalar', {
            'classes': ('collapse',),
            'description': SLUG_HELP,
            'fields': ('slug', 'order'),
        }),
    )


@admin.register(models.Doctor, site=mrii_admin_site)
class DoctorAdmin(AutoTranslateAdmin):
    list_display = ('name', 'staff_kind', 'specialty_uz', 'experience_uz', 'order', 'is_active', 'preview', 'quick_delete')
    list_editable = ('order', 'is_active')
    list_display_links = ('name',)
    list_filter = ('staff_kind',)
    search_fields = ('name', 'specialty_uz', 'specialty_ru', 'specialty_en')
    list_per_page = 25
    actions = ('delete_selected', 'make_inactive', 'make_active')
    prepopulated_fields = {'slug': ('name',)}
    preview = thumb('photo_url', 'photo')
    image_preview = big_preview('photo_url', 'photo')
    readonly_fields = ('image_preview',)
    fieldsets = (
        (None, {
            'description': (
                'Faqat o‘zbekcha yozing — ruscha va inglizchasi saqlaganda o‘zi tarjima qilinadi. '
                'Saytdan olib tashlash: «Saytda ko‘rsatilsin» ni o‘chiring (ma’lumot saqlanadi) yoki pastdagi «O‘chirish» ni bosing.'
            ),
            'fields': ('name', 'image_preview', 'photo', 'role_uz', 'specialty_uz', 'experience_uz', 'about_uz', 'is_active'),
        }),
        ('Qo‘shimcha ma’lumot (ixtiyoriy)', {
            'classes': ('collapse',),
            'description': 'Bo‘sh qolsa, saytda o‘sha qism ko‘rinmaydi. Ta’lim, yo‘nalishlar va tillarni har birini yangi qatordan yozing.',
            'fields': (
                'grade_uz', 'career_uz', 'education_uz', 'focuses_uz', 'languages_uz',
                'papers', 'studies', 'staff_kind', 'photo_url',
            ),
        }),
        ('Русский (avtomatik tarjima)', {
            'classes': ('collapse',),
            'description': LANG_RU,
            'fields': (
                'role_ru', 'specialty_ru', 'grade_ru', 'experience_ru', 'about_ru',
                'education_ru', 'focuses_ru', 'languages_ru', 'career_ru',
            ),
        }),
        ('English (avtomatik tarjima)', {
            'classes': ('collapse',),
            'description': LANG_EN,
            'fields': (
                'role_en', 'specialty_en', 'grade_en', 'experience_en', 'about_en',
                'education_en', 'focuses_en', 'languages_en', 'career_en',
            ),
        }),
        ('Texnik sozlamalar', {
            'classes': ('collapse',),
            'description': SLUG_HELP + ' Rang va tartib raqami odatda o‘zgartirilmaydi.',
            'fields': ('slug', 'color', 'order'),
        }),
    )

    # The website falls back to its built-in doctor list when the admin has none, so the admin must
    # never be left without a visible doctor (it would bring back people who were removed on purpose).
    LAST_DOCTOR_MESSAGE = (
        'Kamida bitta faol shifokor qolishi kerak. Aks holda sayt eski tayyor ro‘yxatni ko‘rsatadi. '
        'Avval yangi shifokorni qo‘shing, keyin eskilarini olib tashlang.'
    )

    def _would_leave_no_active(self, removing_pks):
        return not models.Doctor.objects.filter(is_active=True).exclude(pk__in=list(removing_pks)).exists()

    def delete_model(self, request, obj):
        if obj.is_active and self._would_leave_no_active([obj.pk]):
            self.message_user(request, self.LAST_DOCTOR_MESSAGE, messages.ERROR)
            return
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        if self._would_leave_no_active(queryset.values_list('pk', flat=True)):
            self.message_user(request, self.LAST_DOCTOR_MESSAGE, messages.ERROR)
            return
        super().delete_queryset(request, queryset)

    def save_model(self, request, obj, form, change):
        if change and not obj.is_active and self._would_leave_no_active([obj.pk]):
            obj.is_active = True
            self.message_user(request, self.LAST_DOCTOR_MESSAGE, messages.ERROR)
        super().save_model(request, obj, form, change)

    @admin.display(description='O‘chirish')
    def quick_delete(self, obj):
        from django.urls import reverse

        url = reverse('admin:cms_doctor_delete', args=[obj.pk])
        return format_html(
            '<a class="mrii-row-delete" href="{}">O‘chirish</a>',
            url,
        )

    @admin.action(description='Tanlanganlarni faolsiz qilish (saytdan yashirish)')
    def make_inactive(self, request, queryset):
        if self._would_leave_no_active(queryset.values_list('pk', flat=True)):
            self.message_user(request, self.LAST_DOCTOR_MESSAGE, messages.ERROR)
            return
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} ta shifokor saytdan yashirildi.', messages.SUCCESS)

    @admin.action(description='Tanlanganlarni faol qilish')
    def make_active(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} ta shifokor faollashtirildi.', messages.SUCCESS)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        from django import forms

        if db_field.name == 'color':
            kwargs['widget'] = forms.Select(choices=[
                ('#0B3D6B', 'Klinik ko‘k — standart'),
                ('#0EA5E9', 'Moviy'),
                ('#0d9488', 'Yashil'),
                ('#0369a1', 'To‘q ko‘k'),
                ('#d97706', 'Sariq'),
                ('#7c3aed', 'Binafsha'),
                ('#dc2626', 'Qizil'),
            ])
            kwargs['help_text'] = 'Saytdagi kartochka raqamlari rangi. Bo‘sh qoldirish mumkin.'
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        return field


@admin.register(models.NewsArticle, site=mrii_admin_site)
class NewsArticleAdmin(AutoTranslateAdmin):
    list_display = ('title_uz', 'published_at', 'is_published', 'preview')
    list_editable = ('is_published',)
    search_fields = ('title_uz', 'title_ru', 'title_en', 'slug')
    prepopulated_fields = {'slug': ('title_uz',)}
    list_per_page = 20
    preview = thumb('cover_url', 'cover')
    image_preview = big_preview('cover_url', 'cover')
    readonly_fields = ('image_preview',)
    fieldsets = (
        (None, {
            'description': 'Faqat o‘zbekcha yozing — ruscha va inglizchasi saqlaganda o‘zi tarjima qilinadi. «Saytda ko‘rsatilsin» o‘chiq bo‘lsa, maqola saytda ko‘rinmaydi.',
            'fields': ('title_uz', 'excerpt_uz', 'body_uz', 'image_preview', 'cover', 'published_at', 'is_published'),
        }),
        ('Qo‘shimcha (ixtiyoriy)', {
            'classes': ('collapse',),
            'description': 'Maqola paragraflarini har bir bandni yangi qatordan yozing.',
            'fields': ('category_uz', 'lead_uz', 'category_color', 'cover_url'),
        }),
        ('Русский (avtomatik tarjima)', {
            'classes': ('collapse',),
            'description': LANG_RU,
            'fields': ('category_ru', 'title_ru', 'excerpt_ru', 'lead_ru', 'body_ru'),
        }),
        ('English (avtomatik tarjima)', {
            'classes': ('collapse',),
            'description': LANG_EN,
            'fields': ('category_en', 'title_en', 'excerpt_en', 'lead_en', 'body_en'),
        }),
        ('Texnik sozlamalar', {
            'classes': ('collapse',),
            'description': SLUG_HELP,
            'fields': ('slug',),
        }),
    )


@admin.register(models.AIProduct, site=mrii_admin_site)
class AIProductAdmin(AutoTranslateAdmin):
    list_display = ('name_uz', 'slug', 'metric', 'order', 'is_active', 'preview')
    list_editable = ('order', 'is_active')
    search_fields = ('name_uz', 'slug')
    prepopulated_fields = {'slug': ('name_uz',)}
    preview = thumb('image_url', 'image')
    image_preview = big_preview('image_url', 'image')
    readonly_fields = ('image_preview',)
    fieldsets = (
        ('Asosiy', {
            'description': 'Metrika — katta raqam (masalan: 87%).',
            'fields': ('tag_color', 'metric', 'order', 'is_active'),
        }),
        ('O‘zbekcha', {
            'description': LANG_UZ + ' Xususiyatlar/natijalar/jarayon ro‘yxatlarini har bir bandni yangi qatordan yozing.',
            'fields': (
                'name_uz', 'tag_uz', 'desc_uz', 'features_uz', 'metric_label_uz',
                'overview_uz', 'audience_uz', 'outcomes_uz', 'workflow_uz',
            ),
        }),
        ('Русский', {
            'classes': ('collapse',),
            'description': LANG_RU,
            'fields': (
                'name_ru', 'tag_ru', 'desc_ru', 'features_ru', 'metric_label_ru',
                'overview_ru', 'audience_ru', 'outcomes_ru', 'workflow_ru',
            ),
        }),
        ('English', {
            'classes': ('collapse',),
            'description': LANG_EN,
            'fields': (
                'name_en', 'tag_en', 'desc_en', 'features_en', 'metric_label_en',
                'overview_en', 'audience_en', 'outcomes_en', 'workflow_en',
            ),
        }),
        ('Rasm', {
            'description': IMG_HELP,
            'fields': ('image_preview', 'image', 'image_url'),
        }),
        ('Sahifa manzili', {
            'classes': ('collapse',),
            'description': SLUG_HELP + ' «Ichki kod» faqat dasturchi uchun — yangi mahsulot qo‘shsangiz ham buni bo‘sh qoldirsa bo‘ladi.',
            'fields': ('slug', 'product_key'),
        }),
    )


@admin.register(models.ResearchSection, site=mrii_admin_site)
class ResearchSectionAdmin(AutoTranslateAdmin):
    fieldsets = (
        ('O‘zbekcha', {
            'description': LANG_UZ + ' “Nima uchun” bandlarini har bir bandni yangi qatordan yozing.',
            'fields': (
                'label_uz', 'title1_uz', 'title_em_uz', 'description_uz',
                'why_title_uz', 'why_items_uz', 'sponsor_btn_uz',
            ),
        }),
        ('Русский', {
            'classes': ('collapse',),
            'description': LANG_RU,
            'fields': (
                'label_ru', 'title1_ru', 'title_em_ru', 'description_ru',
                'why_title_ru', 'why_items_ru', 'sponsor_btn_ru',
            ),
        }),
        ('English', {
            'classes': ('collapse',),
            'description': LANG_EN,
            'fields': (
                'label_en', 'title1_en', 'title_em_en', 'description_en',
                'why_title_en', 'why_items_en', 'sponsor_btn_en',
            ),
        }),
    )

    def has_add_permission(self, request):
        return not models.ResearchSection.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.ResearchStudy, site=mrii_admin_site)
class ResearchStudyAdmin(AutoTranslateAdmin):
    list_display = ('study_id', 'title_uz', 'phase', 'status', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('study_id', 'title_uz')
    fieldsets = (
        ('Asosiy', {
            'description': 'Bosqich va holatni ro‘yxatdan tanlang.',
            'fields': ('study_id', 'phase', 'status', 'order', 'is_active'),
        }),
        ('O‘zbekcha', {'description': LANG_UZ, 'fields': ('title_uz', 'area_uz')}),
        ('Русский', {'classes': ('collapse',), 'description': LANG_RU, 'fields': ('title_ru', 'area_ru')}),
        ('English', {'classes': ('collapse',), 'description': LANG_EN, 'fields': ('title_en', 'area_en')}),
    )


@admin.register(models.ResearchCapability, site=mrii_admin_site)
class ResearchCapabilityAdmin(AutoTranslateAdmin):
    list_display = ('label_uz', 'value', 'highlight', 'order')
    list_editable = ('order', 'highlight')
    fieldsets = (
        ('Asosiy', {
            'description': 'Qiymat — raqam/yozuv (masalan: 18+, 50 000+). Ajratib ko‘rsatish — kattaroq/rangli chiqadi.',
            'fields': ('value', 'highlight', 'order'),
        }),
        ('O‘zbekcha', {'fields': ('label_uz',)}),
        ('Русский', {'classes': ('collapse',), 'fields': ('label_ru',)}),
        ('English', {'classes': ('collapse',), 'fields': ('label_en',)}),
    )


# Not registered: the live Klinik baza page (src/components/Education.tsx)
# reads from src/data/educationCopy.ts, not this model or /api/education/ —
# editing this here has no effect on the site. Re-add
# `@admin.register(models.EducationTrack, site=mrii_admin_site)` above this
# class once the frontend actually consumes the CMS data.
class EducationTrackAdmin(AutoTranslateAdmin):
    list_display = ('audience_uz', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    inlines = [EducationProgramInline]
    fieldsets = (
        ('Asosiy', {
            'description': 'Pastdagi jadvalda shu yo‘nalish dasturlarini qo‘shing.',
            'fields': ('color', 'icon', 'order', 'is_active'),
        }),
        ('O‘zbekcha', {'description': LANG_UZ, 'fields': ('audience_uz',)}),
        ('Русский', {'classes': ('collapse',), 'description': LANG_RU, 'fields': ('audience_ru',)}),
        ('English', {'classes': ('collapse',), 'description': LANG_EN, 'fields': ('audience_en',)}),
    )


@admin.register(models.Testimonial, site=mrii_admin_site)
class TestimonialAdmin(AutoTranslateAdmin):
    list_display = ('author_uz', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    fieldsets = (
        ('Asosiy', {'fields': ('order', 'is_active')}),
        ('O‘zbekcha', {
            'description': LANG_UZ,
            'fields': ('quote_uz', 'author_uz', 'role_uz'),
        }),
        ('Русский', {
            'classes': ('collapse',),
            'description': LANG_RU,
            'fields': ('quote_ru', 'author_ru', 'role_ru'),
        }),
        ('English', {
            'classes': ('collapse',),
            'description': LANG_EN,
            'fields': ('quote_en', 'author_en', 'role_en'),
        }),
    )


@admin.register(models.Vacancy, site=mrii_admin_site)
class VacancyAdmin(AutoTranslateAdmin):
    list_display = ('title_uz', 'category', 'employment', 'deadline', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    list_filter = ('category', 'employment', 'is_active')
    search_fields = ('title_uz', 'title_ru', 'title_en', 'slug', 'department_uz')
    prepopulated_fields = {'slug': ('title_uz',)}
    date_hierarchy = 'deadline'
    fieldsets = (
        ('Asosiy', {
            'description': 'Faol bo‘lmagan vakansiya saytda ko‘rinmaydi.',
            'fields': ('category', 'employment', 'deadline', 'order', 'is_active'),
        }),
        ('O‘zbekcha', {
            'description': f'{LANG_UZ} {AUTO_TIP} Talablarni har bir bandni yangi qatordan yozing.',
            'fields': (
                'title_uz',
                'department_uz',
                'location_uz',
                'experience_uz',
                'description_uz',
                'requirements_uz',
            ),
        }),
        ('Русский', {
            'classes': ('collapse',),
            'description': LANG_RU,
            'fields': (
                'title_ru',
                'department_ru',
                'location_ru',
                'experience_ru',
                'description_ru',
                'requirements_ru',
            ),
        }),
        ('English', {
            'classes': ('collapse',),
            'description': LANG_EN,
            'fields': (
                'title_en',
                'department_en',
                'location_en',
                'experience_en',
                'description_en',
                'requirements_en',
            ),
        }),
        ('Sahifa manzili', {
            'classes': ('collapse',),
            'description': SLUG_HELP,
            'fields': ('slug',),
        }),
    )


@admin.register(models.ClinicTourVideo, site=mrii_admin_site)
class ClinicTourVideoAdmin(AutoTranslateAdmin):
    list_display = ('video_key', 'order', 'is_active', 'preview', 'has_video')
    list_editable = ('order', 'is_active')
    list_display_links = ('video_key',)
    preview = thumb('poster_url', 'poster')
    image_preview = big_preview('poster_url', 'poster')
    readonly_fields = ('image_preview',)

    @admin.display(description='Video', boolean=True)
    def has_video(self, obj):
        return bool(obj.video or obj.video_url)

    fieldsets = (
        ('Asosiy', {
            'description': (
                'Video turi saytdagi bo‘lim bilan mos keladi. '
                'Sarlavha va tavsiflar frontend tarjimalarida.'
            ),
            'fields': ('video_key', 'order', 'is_active'),
        }),
        ('Video', {
            'description': VIDEO_HELP,
            'fields': ('video', 'video_url'),
        }),
        ('Poster', {
            'description': IMG_HELP + ' Play tugmasidan oldin ko‘rinadigan kadr.',
            'fields': ('image_preview', 'poster', 'poster_url'),
        }),
    )


@admin.register(models.Inquiry, site=mrii_admin_site)
class InquiryAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        is_hr_only = (
            not request.user.is_superuser
            and request.user.groups.filter(name='HR bo‘limi').exists()
        )
        if is_hr_only:
            # HR faqat vakansiyaga kelgan arizalarni ko'radi — bemor tibbiy
            # ma'lumotlari (allergiya, tibbiy tarix) boshqa maqsaddagi
            # murojaatlarda bo'lgani uchun ularni umuman ko'rsatmaymiz.
            qs = qs.filter(intent=models.Inquiry.Intent.CAREER)
        return qs

    # Who wrote, how to reach them, what they want, what we did about it — in the order a
    # person reads it. The long technical request number is left out of the table (it is in the
    # record, and the search box finds it) so the columns fit on screen.
    list_display = (
        'name',
        'phone',
        'intent',
        'status',
        'answer_state',
        'resume_link',
        'created_day',
    )
    list_display_links = ('name',)
    list_filter = ('intent', 'status', 'created_at')
    search_fields = (
        'request_id',
        'name',
        'phone',
        'email',
        'topic',
        'clinic',
        'product_slug',
        'message',
        'medical_history',
        'allergies',
    )
    list_editable = ('status',)
    readonly_fields = (
        'request_id',
        'intent',
        'name',
        'phone',
        'email',
        'topic',
        'clinic',
        'product_slug',
        'medical_history',
        'allergies',
        'message',
        'resume_link',
        'lang',
        'source_path',
        'created_at',
        'updated_at',
    )
    ordering = ('-created_at',)
    fieldsets = (
        ('Holat va javob', {
            'fields': ('status', 'advice', 'notes'),
            'description': '«Javob / maslahat» to‘ldirilsa bemor murojaat raqami orqali o‘qiydi. Telefon orqali ham bog‘laning.',
        }),
        ('Bemor anketasi', {
            'fields': (
                'request_id',
                'intent',
                'name',
                'phone',
                'email',
                'medical_history',
                'allergies',
                'message',
                'resume_link',
                'topic',
                'clinic',
                'product_slug',
            ),
        }),
        ('Meta', {'fields': ('lang', 'source_path', 'created_at', 'updated_at')}),
    )

    @admin.display(description='Javob', ordering='advice')
    def answer_state(self, obj):
        if (obj.advice or '').strip():
            return format_html('<span class="m-badge m-badge--ok">Javob berilgan</span>')
        return format_html('<span class="m-badge m-badge--wait">Javob kutilmoqda</span>')

    @admin.display(description='Kelgan sana', ordering='created_at')
    def created_day(self, obj):
        from django.utils import timezone

        return timezone.localtime(obj.created_at).strftime('%d.%m.%Y %H:%M')

    @admin.display(description='Rezyume')
    def resume_link(self, obj):
        if not obj.resume:
            return '—'
        url = reverse('admin:cms_inquiry_resume', args=[obj.pk])
        return format_html('<a href="{}" target="_blank" rel="noopener">Yuklab olish</a>', url)

    def has_add_permission(self, request):
        return False


@admin.register(models.HRTelegramUser, site=mrii_admin_site)
class HRTelegramUserAdmin(admin.ModelAdmin):
    """Who may use the HR Telegram Mini App. Superusers only (not in the HR group's permissions)."""

    list_display = ('name', 'telegram_id', 'is_active', 'created_at')
    list_editable = ('is_active',)
    search_fields = ('name', 'telegram_id')
    fields = ('name', 'telegram_id', 'is_active')


@admin.register(models.TextOverride, site=mrii_admin_site)
class TextOverrideAdmin(admin.ModelAdmin):
    """Raw list of edited texts. Day-to-day editing happens on the «Sayt matnlari» page."""

    list_display = ('key', 'uz', 'ru', 'en', 'kaa', 'updated_at')
    search_fields = ('key', 'uz', 'ru', 'en', 'kaa')
    readonly_fields = ('key',)

    def has_add_permission(self, request):
        return False


# Keep default site labels in sync if anything still references admin.site
admin.site.site_header = mrii_admin_site.site_header
admin.site.site_title = mrii_admin_site.site_title
admin.site.index_title = mrii_admin_site.index_title


@admin.register(models.PriceCategory, site=mrii_admin_site)
class PriceCategoryAdmin(AutoTranslateAdmin):
    list_display = ('name_uz', 'name_ru', 'name_en', 'order', 'service_count')
    list_editable = ('order',)
    search_fields = ('name_uz', 'name_ru', 'name_en')
    fieldsets = (
        (None, {
            'description': 'Narxlar ro‘yxatidagi bo‘lim nomi (masalan «Laboratoriya»). Xizmatlar shu bo‘lim ostida chiqadi.',
            'fields': ('name_uz', 'name_ru', 'name_en', 'name_kaa', 'order'),
        }),
    )

    @admin.display(description='Xizmatlar soni')
    def service_count(self, obj):
        return obj.items.count()


@admin.register(models.PriceItem, site=mrii_admin_site)
class PriceItemAdmin(AutoTranslateAdmin):
    list_display = ('name_uz', 'category', 'price_citizen', 'price_foreign', 'is_active')
    list_editable = ('price_citizen', 'price_foreign', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('name_uz', 'name_ru', 'name_en')
    list_per_page = 60
    autocomplete_fields = ()
    fieldsets = (
        ('Xizmat', {
            'description': 'Narxlar sahifasidagi bitta qator. RU/EN ni bo‘sh qoldirsangiz, saqlashda o‘zbekchadan avtomatik tarjima qilinadi.',
            'fields': ('category', 'name_uz', 'name_ru', 'name_en', 'name_kaa'),
        }),
        ('Narx', {
            'fields': ('price_citizen', 'price_foreign', 'is_active', 'order'),
        }),
        ('Joylashuvi (ixtiyoriy)', {
            'classes': ('collapse',),
            'fields': ('location_uz', 'location_ru', 'location_en', 'location_kaa'),
        }),
    )


class CheckupTierInline(admin.StackedInline):
    model = models.CheckupTier
    extra = 0
    max_num = 3
    fieldsets = (
        (None, {
            'fields': ('tier', 'price'),
        }),
        ('Nimalar kiradi (har qatorga bitta band)', {
            'fields': ('includes_uz', 'includes_ru', 'includes_en', 'includes_kaa'),
        }),
        ('Izoh (har qatorga bitta; saytda birinchisi chiqadi)', {
            'classes': ('collapse',),
            'fields': ('notes_uz', 'notes_ru', 'notes_en', 'notes_kaa'),
        }),
    )


@admin.register(models.CheckupDirection, site=mrii_admin_site)
class CheckupDirectionAdmin(AutoTranslateAdmin):
    list_display = ('title_uz', 'slug', 'accent', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    inlines = [CheckupTierInline]
    fieldsets = (
        (None, {
            'description': 'Check-up paketi: yo‘nalish (masalan «Kardiologiya») va uning 3 ta paketi — Layt, Standart, Premium. Narx va tarkibni o‘zgartirish uchun sahifani PASTGA aylantiring: u yerda Layt, Standart va Premium bloklari bor (narx — «Narxi» maydonida, tarkib — «Nimalar kiradi» ro‘yxatida). Oxirida «Saqlash» ni bosing.',
            'fields': ('title_uz', 'title_ru', 'title_en', 'title_kaa', 'slug', 'accent', 'order', 'is_active'),
        }),
    )

    def get_readonly_fields(self, request, obj=None):
        return ('slug',) if obj else ()


@admin.register(models.AssetOverride, site=mrii_admin_site)
class AssetOverrideAdmin(admin.ModelAdmin):
    """Technical list only — editors use the «Sayt rasmlari» page."""

    list_display = ('path', 'updated_at')
    search_fields = ('path',)
    readonly_fields = ('path', 'file')

    def has_add_permission(self, request):
        return False


@admin.register(models.DoctorReview, site=mrii_admin_site)
class DoctorReviewAdmin(admin.ModelAdmin):
    """Patients write reviews on the doctor pages; nothing is public until it is approved here."""

    list_display = ('status', 'doctor', 'stars', 'short_text', 'name', 'created_at')
    list_display_links = ('short_text',)
    list_filter = ('is_approved', 'doctor')
    search_fields = ('text', 'name', 'doctor__name')
    actions = ('approve', 'hide', 'delete_selected')
    list_per_page = 30
    readonly_fields = ('doctor', 'rating', 'created_at')
    fields = ('doctor', 'rating', 'name', 'text', 'is_approved', 'created_at')

    def has_add_permission(self, request):
        return False  # only visitors write reviews

    @admin.display(description='Holati', ordering='is_approved')
    def status(self, obj):
        return 'Saytda' if obj.is_approved else 'Tekshiruv kutmoqda'

    @admin.display(description='Baho', ordering='rating')
    def stars(self, obj):
        return '★' * obj.rating + '☆' * (5 - obj.rating)

    @admin.display(description='Sharh')
    def short_text(self, obj):
        return obj.text if len(obj.text) <= 80 else obj.text[:77] + '…'

    @admin.action(description='Tanlanganlarni saytda ko‘rsatish (tasdiqlash)')
    def approve(self, request, queryset):
        n = queryset.update(is_approved=True)
        self.message_user(request, f'{n} ta sharh saytda ko‘rsatiladi.', messages.SUCCESS)

    @admin.action(description='Tanlanganlarni saytdan yashirish')
    def hide(self, request, queryset):
        n = queryset.update(is_approved=False)
        self.message_user(request, f'{n} ta sharh yashirildi.', messages.SUCCESS)
