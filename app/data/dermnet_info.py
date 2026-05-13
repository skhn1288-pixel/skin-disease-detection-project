"""DermNet-style class info (Indonesian: penyebab / pengobatan). Pair with dermnet_class_labels.json order."""

DISEASE_INFO = {
    "Acne and Rosacea": {
        "penyebab": "Disebabkan oleh penyumbatan pori-pori kulit oleh minyak dan sel kulit mati, serta peradangan. Rosacea dipicu oleh faktor genetik, lingkungan, dan pembuluh darah yang melebar.",
        "pengobatan": "Gunakan pembersih wajah yang lembut, retinoid topikal, benzoyl peroxide, atau antibiotik. Untuk rosacea, hindari pemicu seperti makanan pedas dan alkohol. Konsultasikan dengan dokter untuk terapi laser atau obat resep.",
    },
    "Actinic Keratosis Basal Cell Carcinoma": {
        "penyebab": "Paparan sinar UV matahari dalam jangka panjang menyebabkan kerusakan kulit dan pertumbuhan sel abnormal. Actinic keratosis dapat berkembang menjadi kanker kulit.",
        "pengobatan": "Cryotherapy (pembekuan), krim topikal (5-fluorouracil, imiquimod), terapi fotodinamik, atau pembedahan untuk menghilangkan lesi. Penting untuk rutin memeriksakan diri ke dokter kulit.",
    },
    "Atopic Dermatitis": {
        "penyebab": "Kondisi genetik yang menyebabkan kulit menjadi kering, gatal, dan meradang. Dipicu oleh alergen, stres, cuaca kering, dan sabun keras.",
        "pengobatan": "Gunakan pelembab secara teratur, hindari pemicu alergi, kortikosteroid topikal, antihistamin untuk gatal, dan dalam kasus parah, imunosupresan atau terapi biologis.",
    },
    "Bullous Disease": {
        "penyebab": "Penyakit autoimun di mana sistem kekebalan tubuh menyerang kulit, menyebabkan lepuhan besar berisi cairan.",
        "pengobatan": "Kortikosteroid sistemik, imunosupresan, dapsone, atau terapi biologis. Perawatan luka yang baik untuk mencegah infeksi sekunder.",
    },
    "Cellulitis Impetigo": {
        "penyebab": "Infeksi bakteri (biasanya Streptococcus atau Staphylococcus) yang masuk melalui luka atau lecet pada kulit.",
        "pengobatan": "Antibiotik oral atau topikal (seperti mupirocin untuk impetigo). Untuk cellulitis yang parah, mungkin diperlukan antibiotik intravena dan perawatan di rumah sakit.",
    },
    "Eczema": {
        "penyebab": "Peradangan kulit kronis yang dipicu oleh genetik, alergen, iritasi, stres, dan cuaca ekstrem.",
        "pengobatan": "Pelembab intensif, kortikosteroid topikal, penghambat kalsineurin, antihistamin, dan terapi cahaya UV dalam kasus yang parah.",
    },
    "Exanthems and Drug Eruptions": {
        "penyebab": "Reaksi alergi terhadap obat-obatan atau infeksi virus yang menyebabkan ruam kulit luas.",
        "pengobatan": "Hentikan obat penyebab (dengan pengawasan dokter), antihistamin, kortikosteroid topikal atau sistemik. Untuk kasus berat, mungkin diperlukan rawat inap.",
    },
    "Hair Loss Alopecia": {
        "penyebab": "Dapat disebabkan oleh genetik (alopecia androgenetik), autoimun (alopecia areata), stres, hormon, atau kekurangan nutrisi.",
        "pengobatan": "Minoxidil topikal, finasteride (untuk pria), kortikosteroid injeksi untuk alopecia areata, terapi laser, atau transplantasi rambut.",
    },
    "Herpes HPV": {
        "penyebab": "Infeksi virus herpes simpleks (HSV) atau human papillomavirus (HPV) yang menyebar melalui kontak langsung.",
        "pengobatan": "Antiviral seperti acyclovir untuk herpes. Untuk HPV, pengobatan kutil dengan cryotherapy, asam salisilat, atau laser. Vaksinasi HPV untuk pencegahan.",
    },
    "Light Diseases and Disorders of Pigmentation": {
        "penyebab": "Gangguan produksi melanin akibat paparan sinar UV, genetik, trauma, atau kondisi autoimun seperti vitiligo.",
        "pengobatan": "Tabir surya SPF tinggi, krim pemutih (hydroquinone), retinoid, terapi laser, atau fototerapi untuk vitiligo.",
    },
    "Lupus": {
        "penyebab": "Penyakit autoimun sistemik yang dapat menyebabkan ruam kupu-kupu di wajah dan lesi kulit lainnya.",
        "pengobatan": "Kortikosteroid topikal atau sistemik, hydroxychloroquine, imunosupresan, dan perlindungan dari sinar matahari.",
    },
    "Melanoma Skin Cancer Nevi and Moles": {
        "penyebab": "Kanker kulit yang berkembang dari melanosit, sering dipicu oleh paparan sinar UV berlebihan dan riwayat tahi lalat abnormal.",
        "pengobatan": "Pembedahan untuk mengangkat melanoma, imunoterapi, terapi target, kemoterapi, atau radioterapi untuk stadium lanjut. Deteksi dini sangat penting.",
    },
    "Nail Fungus": {
        "penyebab": "Infeksi jamur pada kuku (onychomycosis) yang menyebabkan kuku menebal, berubah warna, dan rapuh.",
        "pengobatan": "Antifungi oral (terbinafine, itraconazole), lacquer antifungi topikal, atau terapi laser. Pengobatan membutuhkan waktu beberapa bulan.",
    },
    "Normal Skin": {
        "penyebab": "Tidak ada kondisi patologis. Kulit sehat tanpa kelainan.",
        "pengobatan": "Tidak diperlukan pengobatan. Pertahankan kesehatan kulit dengan rutinitas perawatan yang baik: pembersih lembut, pelembab, dan tabir surya.",
    },
    "Poison Ivy": {
        "penyebab": "Reaksi alergi terhadap urushiol, minyak dari tanaman poison ivy, poison oak, atau poison sumac.",
        "pengobatan": "Cuci area yang terkena segera, kompres dingin, kalamin lotion, kortikosteroid topikal, atau antihistamin oral untuk mengurangi gatal.",
    },
    "Psoriasis Lichen Planus": {
        "penyebab": "Penyakit autoimun yang menyebabkan pertumbuhan sel kulit terlalu cepat, membentuk plak bersisik. Lichen planus adalah kondisi inflamasi kulit dan mukosa.",
        "pengobatan": "Kortikosteroid topikal, vitamin D analog, retinoid, fototerapi UV, atau obat sistemik seperti methotrexate dan biologics.",
    },
    "Scabies Lyme Disease": {
        "penyebab": "Scabies disebabkan oleh tungau yang menggali di kulit. Lyme disease disebabkan oleh bakteri Borrelia melalui gigitan kutu.",
        "pengobatan": "Scabies: permethrin cream atau ivermectin oral. Lyme disease: antibiotik seperti doxycycline atau amoxicillin. Pengobatan dini penting untuk Lyme disease.",
    },
    "Seborrheic Keratoses": {
        "penyebab": "Pertumbuhan kulit jinak yang umum terjadi seiring bertambahnya usia, tidak berbahaya.",
        "pengobatan": "Tidak diperlukan pengobatan kecuali untuk alasan kosmetik. Dapat dihilangkan dengan cryotherapy, electrocautery, atau laser.",
    },
    "Systemic Disease": {
        "penyebab": "Manifestasi kulit dari penyakit sistemik seperti diabetes, penyakit hati, atau gangguan endokrin.",
        "pengobatan": "Mengobati penyakit yang mendasarinya. Konsultasi dengan dokter spesialis untuk penanganan komprehensif.",
    },
    "Tinea Ringworm Candidiasis": {
        "penyebab": "Infeksi jamur pada kulit (dermatofita untuk tinea/ringworm, Candida untuk candidiasis).",
        "pengobatan": "Antifungi topikal (clotrimazole, miconazole) untuk kasus ringan, atau antifungi oral (fluconazole) untuk infeksi luas atau parah.",
    },
    "Urticaria Hives": {
        "penyebab": "Reaksi alergi yang menyebabkan benjolan merah gatal, dipicu oleh makanan, obat, gigitan serangga, atau stres.",
        "pengobatan": "Antihistamin H1 (cetirizine, loratadine), hindari pemicu yang diketahui, dan untuk kasus kronis atau parah, kortikosteroid atau omalizumab.",
    },
    "Vascular Tumors": {
        "penyebab": "Pertumbuhan abnormal pembuluh darah, bisa jinak (hemangioma) atau ganas. Sering bersifat kongenital.",
        "pengobatan": "Observasi untuk hemangioma infantil yang kecil, propranolol untuk hemangioma yang besar atau bermasalah, terapi laser, atau pembedahan.",
    },
    "Vasculitis": {
        "penyebab": "Peradangan pembuluh darah yang dapat disebabkan oleh infeksi, obat-obatan, atau penyakit autoimun.",
        "pengobatan": "Kortikosteroid sistemik, imunosupresan (cyclophosphamide, azathioprine), dan pengobatan penyakit yang mendasari.",
    },
    "Warts Molluscum": {
        "penyebab": "Kutil disebabkan oleh HPV, molluscum contagiosum disebabkan oleh virus poxvirus. Keduanya menular melalui kontak.",
        "pengobatan": "Cryotherapy, asam salisilat, cantharidine, kuretase, atau laser. Molluscum sering sembuh sendiri pada anak-anak.",
    },
}
