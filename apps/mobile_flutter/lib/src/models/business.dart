class Business {
  const Business({
    required this.id,
    required this.slug,
    required this.publicName,
    required this.taxCountry,
    required this.timezone,
    required this.defaultCurrency,
    required this.status,
    required this.membershipId,
    required this.memberRole,
    required this.membershipStatus,
    this.legalName,
  });

  final String id;
  final String slug;
  final String publicName;
  final String? legalName;
  final String taxCountry;
  final String timezone;
  final String defaultCurrency;
  final String status;
  final String membershipId;
  final String memberRole;
  final String membershipStatus;

  bool get isActive => status == 'active' && membershipStatus == 'active';
  bool get canManage =>
      isActive && (memberRole == 'owner' || memberRole == 'manager');

  factory Business.fromJson(Map<String, dynamic> json) {
    return Business(
      id: json['id'] as String,
      slug: json['slug'] as String,
      publicName: json['public_name'] as String,
      legalName: json['legal_name'] as String?,
      taxCountry: json['tax_country'] as String,
      timezone: json['timezone'] as String,
      defaultCurrency: json['default_currency'] as String,
      status: json['status'] as String,
      membershipId: json['membership_id'] as String,
      memberRole: json['member_role'] as String,
      membershipStatus: json['membership_status'] as String,
    );
  }
}

class BusinessMember {
  const BusinessMember({
    required this.id,
    required this.businessId,
    required this.userId,
    required this.email,
    required this.role,
    required this.status,
    this.name,
  });

  final String id;
  final String businessId;
  final String userId;
  final String email;
  final String? name;
  final String role;
  final String status;

  factory BusinessMember.fromJson(Map<String, dynamic> json) {
    return BusinessMember(
      id: json['id'] as String,
      businessId: json['business_id'] as String,
      userId: json['user_id'] as String,
      email: json['email'] as String,
      name: json['name'] as String?,
      role: json['role'] as String,
      status: json['status'] as String,
    );
  }
}
