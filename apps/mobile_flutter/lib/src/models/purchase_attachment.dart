class PurchaseAttachment {
  PurchaseAttachment({
    required this.id,
    required this.purchaseId,
    required this.fileName,
    required this.contentType,
    required this.filePath,
    required this.sizeBytes,
  });

  final String id;
  final String purchaseId;
  final String fileName;
  final String contentType;
  final String filePath;
  final int sizeBytes;

  factory PurchaseAttachment.fromJson(Map<String, dynamic> json) {
    return PurchaseAttachment(
      id: json['id'] as String,
      purchaseId: json['purchase_id'] as String,
      fileName: json['file_name'] as String,
      contentType: json['content_type'] as String,
      filePath: json['file_path'] as String,
      sizeBytes: json['size_bytes'] as int,
    );
  }
}
