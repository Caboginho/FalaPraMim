class Supplier {
  Supplier({
    required this.id,
    required this.ownerEmail,
    required this.supplierType,
    required this.name,
    this.contactName,
    this.phone,
    this.email,
    this.taxId,
    this.addressLine,
    this.city,
    this.state,
    this.postalCode,
    this.pixKey,
    this.bankName,
    this.bankAgency,
    this.bankAccount,
    this.adminProfileId,
  });

  final String id;
  final String ownerEmail;
  final String supplierType;
  final String name;
  final String? contactName;
  final String? phone;
  final String? email;
  final String? taxId;
  final String? addressLine;
  final String? city;
  final String? state;
  final String? postalCode;
  final String? pixKey;
  final String? bankName;
  final String? bankAgency;
  final String? bankAccount;
  final String? adminProfileId;

  factory Supplier.fromJson(Map<String, dynamic> json) {
    return Supplier(
      id: json['id'] as String,
      ownerEmail: json['owner_email'] as String,
      supplierType: json['supplier_type'] as String,
      name: json['name'] as String,
      contactName: json['contact_name'] as String?,
      phone: json['phone'] as String?,
      email: json['email'] as String?,
      taxId: json['tax_id'] as String?,
      addressLine: json['address_line'] as String?,
      city: json['city'] as String?,
      state: json['state'] as String?,
      postalCode: json['postal_code'] as String?,
      pixKey: json['pix_key'] as String?,
      bankName: json['bank_name'] as String?,
      bankAgency: json['bank_agency'] as String?,
      bankAccount: json['bank_account'] as String?,
      adminProfileId: json['admin_profile_id'] as String?,
    );
  }
}

class PlatformVendor {
  PlatformVendor({
    required this.id,
    required this.ownerEmail,
    required this.businessName,
    required this.contactName,
    required this.phone,
  });

  final String id;
  final String ownerEmail;
  final String businessName;
  final String contactName;
  final String phone;

  factory PlatformVendor.fromJson(Map<String, dynamic> json) {
    return PlatformVendor(
      id: json['id'] as String,
      ownerEmail: json['owner_email'] as String,
      businessName: json['business_name'] as String,
      contactName: json['contact_name'] as String,
      phone: json['phone'] as String,
    );
  }
}
