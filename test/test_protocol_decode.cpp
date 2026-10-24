#include <gtest/gtest.h>

#include <cstdint>
#include <string>
#include <vector>

#include "auto_serial_bridge/generated/generated_bindings.hpp"

using auto_serial_bridge::generated::describe_packet;

TEST(ProtocolDecodeTest, HeartbeatPreservesCounter)
{
  for (const auto & payload : std::vector<std::vector<uint8_t>>{
    {0, 0, 0, 0}, {42, 0, 0, 0}, {255, 255, 255, 255}})
  {
    uint32_t count = 0;
    for (size_t i = 0; i < payload.size(); ++i) {
      count |= static_cast<uint32_t>(payload[i]) << (i * 8);
    }
    const auto decoded = describe_packet(PACKET_ID_HEARTBEAT, payload);
    EXPECT_NE(decoded.find("count=" + std::to_string(count)), std::string::npos);
  }
}

TEST(ProtocolDecodeTest, HandshakePreservesReceivedHash)
{
  const auto decoded = describe_packet(PACKET_ID_HANDSHAKE, {0x78, 0x56, 0x34, 0x12});
  EXPECT_NE(decoded.find("protocol_hash=" + std::to_string(0x12345678)), std::string::npos);
}

TEST(ProtocolDecodeTest, AckPreservesPacketIdAndSequence)
{
  const auto decoded = describe_packet(PACKET_ID_ACK, {0x42, 0xFF});
  EXPECT_NE(decoded.find("acked_id=66"), std::string::npos);
  EXPECT_NE(decoded.find("ack_seq=255"), std::string::npos);
}

TEST(ProtocolDecodeTest, TruncatedPayloadDoesNotDecodeFields)
{
  for (size_t size = 0; size < sizeof(Packet_Heartbeat); ++size) {
    const auto decoded = describe_packet(PACKET_ID_HEARTBEAT, std::vector<uint8_t>(size));
    EXPECT_FALSE(decoded.empty());
    EXPECT_EQ(decoded.find("count="), std::string::npos);
  }
}
