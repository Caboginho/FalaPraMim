class AdminProfile {
  AdminProfile({
    required this.id,
    required this.ownerEmail,
    required this.businessName,
    required this.contactName,
    required this.phone,
    required this.addressLine,
    required this.city,
    required this.state,
    required this.postalCode,
    required this.cpfCnpj,
    required this.pixKey,
    required this.bankName,
    required this.bankAgency,
    required this.bankAccount,
  });

  final String id;
  final String ownerEmail;
  final String businessName;
  final String contactName;
  final String phone;
  final String addressLine;
  final String city;
  final String state;
  final String postalCode;
  final String cpfCnpj;
  final String pixKey;
  final String bankName;
  final String bankAgency;
  final String bankAccount;

  factory AdminProfile.fromJson(Map<String, dynamic> json) {
    return AdminProfile(
      id: json['id'] as String,
      ownerEmail: json['owner_email'] as String,
      businessName: json['business_name'] as String,
      contactName: json['contact_name'] as String,
      phone: json['phone'] as String,
      addressLine: json['address_line'] as String,
      city: json['city'] as String,
      state: json['state'] as String,
      postalCode: json['postal_code'] as String,
      cpfCnpj: json['cpf_cnpj'] as String,
      pixKey: json['pix_key'] as String,
      bankName: json['bank_name'] as String,
      bankAgency: json['bank_agency'] as String,
      bankAccount: json['bank_account'] as String,
    );
  }
}
