#!/usr/bin/env python3
"""
Debug script to check available algorithms in liboqs
"""

try:
    import oqs
    from oqs import get_enabled_kem_mechanisms
    
    print("=" * 60)
    print("🔍 LIBOQS ALGORITHM ANALYSIS")
    print("=" * 60)
    
    mechanisms = get_enabled_kem_mechanisms()
    print(f"📊 Total KEM mechanisms: {len(mechanisms)}")
    print()
    
    # Filter for ML-KEM and Kyber variants
    ml_kem_mechs = [m for m in mechanisms if 'ml-kem' in m.lower()]
    kyber_mechs = [m for m in mechanisms if 'kyber' in m.lower()]
    
    print("🎯 ML-KEM Mechanisms:")
    if ml_kem_mechs:
        for alg in sorted(ml_kem_mechs):
            print(f"  - {alg}")
    else:
        print("  ❌ No ML-KEM mechanisms found")
    
    print()
    print("🔑 Kyber Mechanisms:")
    if kyber_mechs:
        for alg in sorted(kyber_mechs):
            print(f"  - {alg}")
    else:
        print("  ❌ No Kyber mechanisms found")
    
    print()
    print("📋 All Available Mechanisms:")
    for alg in sorted(mechanisms):
        if any(keyword in alg.lower() for keyword in ['kyber', 'ml-kem', 'kem']):
            print(f"  ✅ {alg}")
    
    print()
    print("=" * 60)
    print("🧪 TESTING DIFFERENT ALGORITHMS")
    print("=" * 60)
    
    # Test different algorithm names
    test_algorithms = [
        "Kyber768",
        "ML-KEM-768", 
        "MLKEM768",
        "ml-kem-768",
        "ML_KEM_768"
    ]
    
    for alg_name in test_algorithms:
        try:
            kem = oqs.KeyEncapsulation(alg_name)
            pub_key = kem.generate_keypair()
            priv_key = kem.export_secret_key()
            
            print(f"✅ {alg_name}:")
            print(f"   📏 Public key: {len(pub_key)} bytes")
            print(f"   🔒 Private key: {len(priv_key)} bytes")
            
            # Check if this matches ML-KEM-768 spec
            if len(pub_key) == 1184 and len(priv_key) == 2400:
                print(f"   🎯 MATCHES ML-KEM-768 specification!")
            else:
                print(f"   ⚠️  Does not match ML-KEM-768 spec (expected: pub=1184, priv=2400)")
            print()
            
        except Exception as e:
            print(f"❌ {alg_name}: {e}")
    
    print("=" * 60)
    print("💡 RECOMMENDATION")
    print("=" * 60)
    print("Use the algorithm name that:")
    print("1. Has key sizes: pub=1184, priv=2400 bytes")
    print("2. Is marked as 'MATCHES ML-KEM-768 specification!'")
    print("3. This will be FIPS 203 compliant")

except ImportError as e:
    print(f"❌ liboqs not available: {e}")
except Exception as e:
    print(f"❌ Error: {e}")