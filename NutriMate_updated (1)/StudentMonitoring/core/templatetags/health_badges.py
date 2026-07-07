from django import template

register = template.Library()

# Maps HealthRecord.source -> (badge CSS class, display label).
# bluetooth_live is a genuine hardware reading synced from the student's own
# device over Web Bluetooth; simulation is randomly generated sample data
# with no device behind it at all. These are very different trust levels for
# a counselor reviewing a student's health history, so they get distinct
# colors rather than sharing one generic "muted" pill.
_SOURCE_BADGES = {
    'bluetooth_live': ('status-normal', 'Live device'),
    'simulation': ('status-info', 'Simulated'),
    'manual': ('status-muted', 'Manual'),
}
_DEFAULT_BADGE = ('status-muted', None)  # label falls back to the raw value


@register.filter
def source_badge_class(source):
    css_class, _label = _SOURCE_BADGES.get(source, _DEFAULT_BADGE)
    return css_class


@register.filter
def source_badge_label(source):
    _css_class, label = _SOURCE_BADGES.get(source, _DEFAULT_BADGE)
    return label or (source or 'Unknown').replace('_', ' ').title()
